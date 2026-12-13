from pathlib import Path
from backend.ingestion.pdf_loader import load_pdf, ROOT
from backend.ingestion.chunker import chunk_pages


def load_multiple_pdfs(folder):

    all_pages = []

    pdf_files = sorted(Path(folder).glob("*.pdf"))

    for pdf in pdf_files:

        print("Processing:", pdf.name)

        try:
            pages = load_pdf(pdf)
            all_pages.extend(pages)

        except Exception as error:
            print("Error:", pdf.name, error)

    return all_pages


if __name__ == "__main__":

    pages = load_multiple_pdfs(ROOT / "data")

    chunks = chunk_pages(pages)

    print("\nTotal Pages:", len(pages))
    print("Total Chunks:", len(chunks))