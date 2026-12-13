from .pdf_loader import load_pdf, ROOT


def chunk_pages(pages, chunk_size=500, overlap=100):

    if not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunk size or overlap")

    chunks = []

    for page in pages:

        text = page["text"]
        start = 0

        while start < len(text):

            end = min(start + chunk_size, len(text))

            chunk_text = text[start:end]

            chunk_data = {
                "chunk_id": len(chunks) + 1,
                "source": page["source"],
                "page": page["page"],
                "text": chunk_text,
                "start": start,
                "end": end
            }

            chunks.append(chunk_data)

            if end == len(text):
                break

            start = end - overlap

    return chunks


if __name__ == "__main__":

    pdf_path = ROOT / "data" / "sample.pdf"

    pages = load_pdf(pdf_path)

    chunks = chunk_pages(pages)

    print("Total Pages:", len(pages))
    print("Total Chunks:", len(chunks))

    for chunk in chunks[:3]:

        print("\nChunk ID:", chunk["chunk_id"])
        print("Source:", chunk["source"])
        print("Page:", chunk["page"])
        print("Start:", chunk["start"])
        print("End:", chunk["end"])
        print("Text:", chunk["text"][:200])