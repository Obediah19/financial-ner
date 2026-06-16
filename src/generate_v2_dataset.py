import json
import re
import fitz
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

import sys

pdf_name = sys.argv[1]

pdf_path = BASE_DIR / "raw" / "factsheets" / "axis" / pdf_name

toc_path = (
    BASE_DIR
    / "processed"
    / f"{pdf_name.lower().replace('.pdf', '')}_toc.json"
)

output_path = (
    BASE_DIR
    / "processed"
    / f"spacy_training_{pdf_name.lower().replace('.pdf', '')}.json"
)

doc = fitz.open(pdf_path)

with open(toc_path, "r", encoding="utf-8") as f:
    funds = json.load(f)

training_data = []

BAD_WORDS = {
    "CRISIL",
    "ICRA",
    "CARE",
    "Sovereign",
    "Index",
    "NIFTY",
    "Sub Total",
    "Grand Total",
}

for fund in funds:

    page_no = fund["page"] - 1

    if page_no >= len(doc):
        continue

    text = doc.load_page(page_no).get_text("text")

    lines = [
        line.strip()
        for line in text.split("\n")
        if line.strip()
    ]

    entities = []

    i = 0

    while i < len(lines):

        line = lines[i]

        if re.fullmatch(r"\d+\.\d+%", line):

            percentage = line

            company = None

            # ===== Pattern 1 =====
            # Split company names:
            #
            # Cholamandalam Investment and Finance
            # Company Ltd
            # Finance
            # 1.27%
            #
            if (
                i >= 3
                and lines[i - 2] in (
                    "Company Ltd",
                    "Company Limited",
                )
            ):

                company = (
                    lines[i - 3]
                    + " "
                    + lines[i - 2]
                )
                
            # ===== Pattern 1B =====
            #
            # Cholamandalam Investment and Finance Company
            # Ltd
            # Finance
            # 0.85%
            #
            elif (
                i >= 3
                and lines[i - 2] == "Ltd"
            ):

                company = (
                    lines[i - 3]
                    + " "
                    + lines[i - 2]
                )

            # ===== Pattern 2 =====
            # Normal:
            #
            # HDFC Bank Limited
            # Banks
            # 8.79%
            #
            elif i >= 2:

                candidate = lines[i - 2]

                if (
                    (
                        "Limited" in candidate
                        or candidate.endswith("Ltd")
                    )
                    and candidate not in (
                        "Limited",
                        "Ltd",
                        "Company Ltd",
                        "Company Limited",
                    )
                    and not any(
                        bad in candidate
                        for bad in BAD_WORDS
                    )
                ):

                    company = candidate

            if company:

                company_start = text.find(company)

                percentage_start = text.find(
                    percentage,
                    company_start
                )

                if (
                    company_start != -1
                    and percentage_start != -1
                ):

                    entities.append(
                        (
                            company_start,
                            company_start + len(company),
                            "COMPANY",
                        )
                    )

                    entities.append(
                        (
                            percentage_start,
                            percentage_start + len(percentage),
                            "PERCENTAGE",
                        )
                    )

        i += 1

    if len(entities) >= 10:

        entities = sorted(
            entities,
            key=lambda x: x[0]
        )

        cleaned = []

        last_end = -1

        for ent in entities:

            if ent[0] >= last_end:

                cleaned.append(ent)

                last_end = ent[1]

        training_data.append(
            (
                text,
                {
                    "entities": cleaned
                }
            )
        )

print(
    f"Processing {len(funds)} funds..."
)

with open(
    output_path,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        training_data,
        f,
        indent=4,
        ensure_ascii=False,
    )

print(
    f"\nSaved {len(training_data)} training examples."
)

if training_data:

    print("\nExample:\n")

    print(training_data[0][0][:2000])

    print()

    print(training_data[0][1])