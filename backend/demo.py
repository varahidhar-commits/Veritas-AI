from pathlib import Path
import pymupdf

samples = {
    "Team handbook 2025.pdf": [
        "Effective January 2025. Full-time employees receive 15 days of annual leave.",
        "Domestic business travel requires manager approval before booking.",
        "The home office equipment allowance is 300 credits per year.",
        "Expense receipts must be submitted within 30 days of purchase."],
    "Team handbook 2026.pdf": [
        "Effective January 2026. This replaces the 2025 annual leave rule. Full-time employees receive 18 days of annual leave.",
        "International travel requires director approval before booking.",
        "The home office equipment allowance is 450 credits per year.",
        "Expense receipts must be submitted within 21 days of purchase."],
    "Learning policy.pdf": [
        "The training budget is 800 credits per employee per year.",
        "Staff can borrow three books from the library for 14 days.",
        "Mentoring sessions take place every Friday afternoon.",
        "Course certificates are reimbursed after manager approval."]
}

def create(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for name, lines in samples.items():
        path=folder/name
        if path.exists():
            continue
        with pymupdf.open() as doc:
            for line in lines:
                page=doc.new_page()
                page.insert_text((56,70),name[:-4]+"   /   Fictional example",fontsize=16)
                page.insert_textbox((56,110,535,600),line,fontsize=14)
            doc.save(path)

if __name__=="__main__":
    create(Path(__file__).resolve().parents[1]/"data")

