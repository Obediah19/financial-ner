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

for fund in funds[:5]:

    page = fund["page"]  # holdings page = TOC page + 1

    text = doc.load_page(page).get_text("text")

    print("\n" + "=" * 80)
    print(fund["fund_name"])
    print("Holdings page:", page + 1)
    print("=" * 80)

    percentages = re.findall(r"\d+\.\d+%", text)

    print("Percentages found:", percentages[:30])

    print("\nCompany-like lines:\n")

    for line in text.splitlines():

        line = line.strip()

        if any(
            suffix in line
            for suffix in [
                "Limited",
                "Ltd.",
                "Ltd",
                "Bank",
                "Corporation",
            ]
        ):
            print(line)