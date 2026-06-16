import fitz
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

pdf_path = BASE_DIR / "raw" / "factsheets" / "icici" / "ICICI_001.pdf"
toc_path = BASE_DIR / "processed" / "icici_001_toc.json"

output_path = BASE_DIR / "processed" / "spacy_training_icici_001_v2.json"

doc = fitz.open(pdf_path)

with open(toc_path, encoding="utf-8") as f:
    funds = json.load(f)

training_data = []

print(f"Processing {len(funds)} funds...")

for fund in funds:

    try:

        text = doc.load_page(fund["page"]).get_text("text")

    except:

        continue

    lines = [line.strip() for line in text.splitlines()]

    entities = []

    for i, line in enumerate(lines):

        company_match = re.match(
            r"^[•]?\s*([A-Za-z0-9&().,'\- ]+(?:Ltd\.?|Limited))$",
            line
        )

        if not company_match:
            continue

        company = company_match.group(1).strip()
        bad_companies = {
            "Company Ltd.",
            "Company Ltd",
            "Corporation Ltd.",
            "Corporation Ltd",
            "India Ltd.",
            "India Ltd",
            "Zone Ltd.",
            "Zone Ltd",
            "Economic Zone Ltd.",
            "Economic Zone Ltd",
            "Services Ltd.",
            "Services Ltd",
            "Insurance Company Ltd.",
            "Insurance Company Ltd",
            "Chemicals Ltd.",
            "Chemicals Ltd",
            "International Ltd.",
            "International Ltd",
        }

        if company in bad_companies:
            continue

        percentage = None

        for j in range(i + 1, min(i + 5, len(lines))):

            pct_match = re.search(r"(\d+\.\d+%)", lines[j])

            if pct_match:

                percentage = pct_match.group(1)

                break

        if not percentage:
            continue

        company_start = text.find(company)

        if company_start != -1:

            entities.append(
                (
                    company_start,
                    company_start + len(company),
                    "COMPANY",
                )
            )

        pct_start = text.find(
            percentage,
            company_start if company_start != -1 else 0,
        )

        if pct_start != -1:

            entities.append(
                (
                    pct_start,
                    pct_start + len(percentage),
                    "PERCENTAGE",
                )
            )

    entities = sorted(set(entities))

    if len(entities) >= 4:

        training_data.append(
            (
                text,
                {"entities": entities},
            )
        )

with open(output_path, "w", encoding="utf-8") as f:

    json.dump(
        training_data,
        f,
        indent=2,
        ensure_ascii=False,
    )

print(f"\nSaved {len(training_data)} training examples.")

if training_data:

    print("\nExample:\n")

    print(training_data[0][0][:1500])

    print()

    print(training_data[0][1])