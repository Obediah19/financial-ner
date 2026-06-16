import fitz
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

factsheet_root = BASE_DIR / "raw" / "factsheets"

pdf_path = next(
    factsheet_root.rglob("AXIS_001.pdf"),
    None
)

if pdf_path is None:
    raise FileNotFoundError("AXIS_001.pdf not found")
toc_path = BASE_DIR / "processed" / "axis_001_toc.json"

with open(toc_path, "r", encoding="utf-8") as f:
    funds = json.load(f)

print("Using PDF:", pdf_path)
doc = fitz.open(pdf_path)

for fund in funds[:5]:

    page_no = fund["page"]

    page = doc.load_page(page_no - 1)

    text = page.get_text("text")

    print("\n" + "=" * 80)
    print(fund["fund_name"])
    print("=" * 80)

    print(text[:5000])