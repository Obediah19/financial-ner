import fitz
from pathlib import Path

def dump_raw():
    pdf_path = Path("../raw/factsheets/icici/ICICI_001.pdf")
    doc = fitz.open(pdf_path)
    with open("icici_raw_dump.txt", "w", encoding="utf-8") as f:
        for page_num, page in enumerate(doc, start=1):
            f.write(f"--- RAW PAGE {page_num} ---\n")
            f.write(page.get_text("text"))
            f.write("\n")

if __name__ == "__main__":
    dump_raw()
