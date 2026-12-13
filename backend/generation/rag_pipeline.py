import re
import time

from backend.ingestion.multi_loader import load_multiple_pdfs
from backend.verification.document_analysis import DocumentAnalyzer
from backend.verification.verifier import EvidenceVerifier
from backend.ingestion.pdf_loader import ROOT
from backend.ingestion.chunker import chunk_pages
from backend.retrieval.hybrid_search import HybridSearch
from backend.retrieval.reranker import Reranker
from backend.generation.llm import BedrockLLM


class VeritasAI:

    def __init__(self, chunks):

        self.engine = HybridSearch(chunks)
        self.reranker = Reranker()
        self.llm = BedrockLLM()
        self.analyzer = DocumentAnalyzer(self.llm)
        self.verifier = EvidenceVerifier(self.engine.model)

    def ask(self, question):

        start = time.perf_counter()

        results = self.engine.search(
            question,
            top_k=10
        )

        evidence = self.reranker.rerank(
            question,
            results,
            top_k=6
        )

        if not evidence:
            return {
                "answer": "No evidence found.",
                "sources": {},
                "verification": None,
                "latency": round(time.perf_counter() - start, 2)
            }

        sources = {}
        context_parts = []

        for i, item in enumerate(evidence, start=1):

            source_id = f"S{i}"

            sources[source_id] = item

            context_parts.append(
                f"[{source_id}]\n"
                f"Document: {item['source']}\n"
                f"Page: {item['page']}\n"
                f"Content: {item['text']}"
            )

        context = "\n\n".join(context_parts)

        # Document comparison
        if question.lower().startswith("compare"):

            answer = self.analyzer.analyze(
                question,
                sources
            )

        else:

            answer = self.llm.generate(
                question,
                context
            )

        # Citation validation
        citations = set(
            re.findall(r"\[(S\d+)\]", answer)
        )

        if citations - set(sources):
            answer = "Invalid citation detected."

        # Evidence verification
        verification = self.verifier.verify(
            answer,
            sources
        )

        latency = time.perf_counter() - start

        return {
            "answer": answer,
            "sources": sources,
            "verification": verification,
            "latency": round(latency, 2)
        }


if __name__ == "__main__":

    print("Initializing Veritas AI...")

    pages = load_multiple_pdfs(ROOT / "data")

    chunks = chunk_pages(pages)

    if not chunks:
        raise SystemExit("No text found in PDFs.")

    ai = VeritasAI(chunks)

    print("\nVeritas AI is ready!")

    while True:

        question = input("\nYou: ").strip()

        if question.lower() == "exit":
            break

        if not question:
            continue

        result = ai.ask(question)

        if question.lower().startswith("compare"):

            print("\nDocument Intelligence Report")
            print("-----------------------------")

        else:

            print("\nVeritas AI:")

        print(result["answer"])

        verification = result.get("verification")

        if verification:

            print("\nEvidence Analysis")
            print("------------------------")

            print(
                "Status:",
                verification["status"]
            )

            print(
                "Similarity Score:",
                verification["score"]
            )

            print(
                "Citations:",
                verification["citations"]
            )

        print("\nRetrieved Evidence:")

        for source_id, source in result["sources"].items():

            print(
                f"[{source_id}] "
                f"{source['source']} | "
                f"Page {source['page']}"
            )

        print(
            "\nResponse Time:",
            result["latency"],
            "seconds"
        )