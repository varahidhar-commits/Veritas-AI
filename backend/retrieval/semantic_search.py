import os
import numpy as np
from fastembed import TextEmbedding
from backend.ingestion.pdf_loader import load_pdf, ROOT
from backend.ingestion.chunker import chunk_pages
from backend.retrieval.similarity import cosine_similarity


def semantic_search(query, chunks, embeddings, model, top_k=3):

    query_vector = list(model.embed([query]))[0]

    results = []

    for chunk, vector in zip(chunks, embeddings):

        score = cosine_similarity(query_vector, vector)

        results.append({
            **chunk,
            "score": score
        })

    results.sort(key=lambda x: x["score"], reverse=True)

    return results[:top_k]


if __name__ == "__main__":

    model = TextEmbedding(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        cache_dir=os.getenv("VERITAS_CACHE", str(ROOT / ".cache" / "fastembed")),
        threads=2
    )

    pages = load_pdf(ROOT / "data" / "sample.pdf")

    chunks = chunk_pages(pages)

    if not chunks:
        raise SystemExit("No text found in PDF.")

    embeddings = list(
        model.embed(
            [chunk["text"] for chunk in chunks],
            batch_size=8
        )
    )

    print("Veritas AI - Semantic Search Ready")

    while True:

        query = input("\nAsk a question (exit to stop): ").strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        results = semantic_search(
            query, chunks, embeddings, model
        )

        for result in results:

            print("\n------------------------")
            print("Page:", result["page"])
            print("Score:", round(result["score"], 4))
            print("Content:", result["text"])
