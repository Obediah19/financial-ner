import fitz
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

pdf_path = BASE_DIR / "raw" / "factsheets" / "icici" / "ICICI_001.pdf"

toc_path = BASE_DIR / "processed" / "icici_001_toc.json"

doc = fitz.open(pdf_path)

with open(toc_path, encoding="utf-8") as f:
    funds = json.load(f)

# Find Large Cap Fund
fund = next(
    f for f in funds
    if f["fund_name"] == "ICICI Prudential Large Cap Fund"
)

print("Fund:", fund["fund_name"])

text = doc.load_page(fund["page"]).get_text("text")

lines = [line.strip() for line in text.splitlines()]

for i, line in enumerate(lines):

    company_match = re.match(
        r"^[•]?\s*([A-Za-z0-9&().,'\- ]+(?:Ltd\.?|Limited))$",
        line
    )

    if company_match:

        company = company_match.group(1).strip()

        # Look ahead a few lines for percentage
        percentage = None

        for j in range(i + 1, min(i + 5, len(lines))):

            pct_match = re.search(r"(\d+\.\d+%)", lines[j])

            if pct_match:
                percentage = pct_match.group(1)
                break

        if percentage:

            print(company, "->", percentage)