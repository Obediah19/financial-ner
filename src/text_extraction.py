import fitz
import re


pdf_path = r"C:\Users\jaide\Downloads\financial-ner\raw\factsheets\AXIS_001.pdf"

doc = fitz.open(pdf_path)

print("Pages:", len(doc))

for page_num in range(7, 10):  # PDF page indices 7–9 correspond to printed pages 8–10
    page = doc.load_page(page_num)

    text = page.get_text("text")

    print("\n" + "=" * 50)
    print(f"PDF PAGE {page_num + 1}")
    print("=" * 50)

    print(text[:3000])