import os
from fastembed import TextEmbedding
from .pdf_loader import load_pdf, ROOT
from .chunker import chunk_pages


def generate_embeddings(chunks):

    model = TextEmbedding(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        cache_dir=os.getenv("VERITAS_CACHE", str(ROOT / ".cache" / "fastembed")),
        threads=2
    )

    texts = [chunk["text"] for chunk in chunks]

    embeddings = list(model.embed(texts, batch_size=8))

    return embeddings


if __name__ == "__main__":

    pdf_path = ROOT / "data" / "sample.pdf"

    pages = load_pdf(pdf_path)

    chunks = chunk_pages(pages)

    if chunks:

        print("Total Chunks:", len(chunks))

        embeddings = generate_embeddings(chunks)

        print("Total Embeddings:", len(embeddings))

        print("Vector Dimensions:", len(embeddings[0]))

        print("First 10 Values:", embeddings[0][:10])

    else:
        print("No text chunks found.")
