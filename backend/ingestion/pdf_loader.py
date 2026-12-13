from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parents[2]


def load_pdf(pdf_path):
    pages = []

    with pymupdf.open(pdf_path) as document:

        for page_number, page in enumerate(document, start=1):

            text = page.get_text().strip()

            if not text:
                continue

            page_data = {
                "source": pdf_path.name,
                "page": page_number,
                "text": text,
                "character_count": len(text)
            }

            pages.append(page_data)

    return pages


if __name__ == "__main__":
    pdf_path = ROOT / "data" / "sample.pdf"

    result = load_pdf(pdf_path)

    print("Extracted Pages:", len(result))

    if result:
        print("\nFirst Page Metadata:")
        print("Source:", result[0]["source"])
        print("Page:", result[0]["page"])
        print("Characters:", result[0]["character_count"])
        print("Preview:", result[0]["text"][:300])
    else:
        print("No text found.")