import fitz
import json
from pathlib import Path

from toc_extractors.axis import extract_axis
from toc_extractors.hdfc import extract_hdfc
from toc_extractors.icici import extract_icici
from toc_extractors.nippon import extract_nippon
from toc_extractors.sbi import extract_sbi

BASE_DIR = Path(__file__).resolve().parent.parent

factsheet_root = BASE_DIR / "raw" / "factsheets"

pdf_files = list(factsheet_root.rglob("*.pdf"))

print(f"Found {len(pdf_files)} PDF files.\n")

for pdf_path in pdf_files:

    print(f"Processing: {pdf_path.name}")

    doc = fitz.open(pdf_path)

    name = pdf_path.name.upper()

    if "AXIS" in name:

        funds = extract_axis(doc)

    elif "HDFC" in name:

        funds = extract_hdfc(doc)

    elif "ICICI" in name:

        funds = extract_icici(doc)

    elif "NIPPON" in name:

        funds = extract_nippon(doc)

    elif "SBI" in name:

        funds = extract_sbi(doc)

    else:

        print("Unknown AMC\n")
        continue

    output_path = (
        BASE_DIR
        / "processed"
        / f"{pdf_path.stem.lower()}_toc.json"
    )

    with open(output_path, "w", encoding="utf-8") as f:

        json.dump(
            funds,
            f,
            indent=4,
            ensure_ascii=False
        )

    print(
        f"Saved {output_path.name} "
        f"({len(funds)} funds)\n"
    )