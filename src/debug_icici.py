import fitz
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

pdf_path = BASE_DIR / "raw" / "factsheets" / "icici" / "ICICI_001.pdf"

toc_path = BASE_DIR / "processed" / "icici_001_toc.json"

doc = fitz.open(pdf_path)

with open(toc_path, encoding="utf-8") as f:
    funds = json.load(f)

fund = funds[0]

print("Fund:", fund["fund_name"])
print("TOC Page:", fund["page"])

for page_num in range(fund["page"], fund["page"] + 5):

    print("\n" + "=" * 80)
    print("PAGE", page_num)
    print("=" * 80)

    text = doc.load_page(fund["page"]).get_text("text")

    print(text[:2000])