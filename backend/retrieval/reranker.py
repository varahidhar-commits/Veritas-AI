import os
from fastembed.rerank.cross_encoder import TextCrossEncoder

from backend.ingestion.pdf_loader import load_pdf, ROOT
from backend.ingestion.chunker import chunk_pages
from backend.retrieval.hybrid_search import HybridSearch


class Reranker:

    def __init__(self):

        self.model = TextCrossEncoder(
            model_name="Xenova/ms-marco-MiniLM-L-6-v2",
            cache_dir=os.getenv("VERITAS_CACHE", str(ROOT / ".cache" / "fastembed")),
            threads=2
        )

    def rerank(self, query, results, top_k=5):

        if not results:
            return []

        documents = [
            result["text"] for result in results
        ]

        scores = list(
            self.model.rerank(query, documents)
        )

        ranked_results = []

        for result, score in zip(results, scores):

            ranked_results.append({
                **result,
                "rerank_score": float(score)
            })

        ranked_results.sort(
            key=lambda x: x["rerank_score"],
            reverse=True
        )

        return ranked_results[:top_k]


if __name__ == "__main__":

    pages = load_pdf(ROOT / "data" / "sample.pdf")

    chunks = chunk_pages(pages)

    if not chunks:
        raise SystemExit("No text found in PDF.")

    print("Loading Hybrid Search...")

    engine = HybridSearch(chunks)

    print("Loading Cross-Encoder...")

    reranker = Reranker()

    print("Veritas AI - Reranking Ready")

    while True:

        query = input("\nAsk a question: ").strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        results = engine.search(query, top_k=10)

        final_results = reranker.rerank(
            query,
            results,
            top_k=3
        )

        for result in final_results:

            print("\n------------------------")
            print("Source:", result["source"])
            print("Page:", result["page"])
            print("Hybrid Score:", round(result["hybrid_score"], 5))
            print("Rerank Score:", round(result["rerank_score"], 4))
            print("Content:", result["text"])
