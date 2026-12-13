import os
import re
from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models
from rank_bm25 import BM25Okapi

from backend.ingestion.pdf_loader import load_pdf, ROOT
from backend.ingestion.chunker import chunk_pages


class HybridSearch:

    def __init__(self, chunks):

        self.chunks = chunks

        self.model = TextEmbedding(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            cache_dir=os.getenv("VERITAS_CACHE", str(ROOT / ".cache" / "fastembed")),
            threads=2
        )

        self.client = QdrantClient(":memory:")

        self.client.create_collection(
            collection_name="documents",
            vectors_config=models.VectorParams(
                size=384,
                distance=models.Distance.COSINE
            )
        )

        texts = [chunk["text"] for chunk in chunks]

        vectors = list(
            self.model.embed(texts, batch_size=8)
        )

        points = [
            models.PointStruct(
                id=i,
                vector=vector.tolist(),
                payload=chunk
            )
            for i, (vector, chunk) in enumerate(
                zip(vectors, chunks)
            )
        ]

        self.client.upsert(
            collection_name="documents",
            points=points
        )

        self.bm25 = BM25Okapi(
            [self.tokenize(text) for text in texts]
        )

    def tokenize(self, text):

        return re.findall(r"\w+", text.lower())

    def search(self, query, top_k=5):

        query_vector = list(self.model.embed([query]))[0]

        semantic = self.client.query_points(
            collection_name="documents",
            query=query_vector.tolist(),
            limit=20
        ).points

        keyword_scores = self.bm25.get_scores(
            self.tokenize(query)
        )

        keyword_ids = keyword_scores.argsort()[::-1][:20]

        scores = {}

        for rank, point in enumerate(semantic, start=1):

            scores[point.id] = 1 / (60 + rank)

        for rank, idx in enumerate(keyword_ids, start=1):

            idx = int(idx)

            if keyword_scores[idx] <= 0:
                continue

            scores[idx] = scores.get(idx, 0) + 1 / (60 + rank)

        ranked = sorted(
            scores,
            key=scores.get,
            reverse=True
        )

        return [
            {
                **self.chunks[idx],
                "hybrid_score": scores[idx]
            }
            for idx in ranked[:top_k]
        ]


if __name__ == "__main__":

    pages = load_pdf(ROOT / "data" / "sample.pdf")

    chunks = chunk_pages(pages)

    if not chunks:
        raise SystemExit("No text found.")

    print("Building hybrid search engine...")

    engine = HybridSearch(chunks)

    print("Veritas AI - Hybrid Search Ready")

    while True:

        query = input("\nAsk a question: ").strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        results = engine.search(query, top_k=3)

        for result in results:

            print("\n------------------------")
            print("Source:", result["source"])
            print("Page:", result["page"])
            print("Score:", round(result["hybrid_score"], 5))
            print("Content:", result["text"])
