import fitz
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

factsheet_root = BASE_DIR / "raw" / "factsheets"

toc_files = sorted(
    (BASE_DIR / "processed").glob("*_toc.json")
)

output_path = BASE_DIR / "processed" / "final_dataset.json"

dataset = []

print(f"Found {len(toc_files)} TOC files.")

# -----------------------------
# Process first 5 funds ONLY
# -----------------------------

for toc_path in toc_files:

    print("\nProcessing:", toc_path.name)

    pdf_name = toc_path.name.replace("_toc.json", ".pdf").upper()

    pdf_path = next(
        factsheet_root.rglob(pdf_name),
        None
    )

    if pdf_path is None:

        print("PDF not found.")
        continue

    doc = fitz.open(pdf_path)

    with open(toc_path, "r", encoding="utf-8") as f:

        funds = json.load(f)

    for fund in funds:

        page_number = fund["page"]

        try:
            page = doc.load_page(page_number - 1)

        except Exception as e:

            print(f"Skipping page {page_number}: {e}")

            continue

        text = page.get_text("text")

        text = re.sub(r'\s+', ' ', text)

        entities = {
            "fund_name": fund["fund_name"],
            "page": page_number,
            "investment_objective": None,
            "top_holdings": []
        }

        # --------------------------
        # Investment Objective
        # --------------------------

        objective_match = re.search(
            r'INVESTMENT OBJECTIVE:\s*(.*?)\s*Please refer',
            text,
            re.DOTALL
        )

        if objective_match:

            entities["investment_objective"] = (
                objective_match.group(1).strip()
            )
            
        if (
            entities["investment_objective"] is None
            and "investment_objective" in fund
            and fund["investment_objective"]
        ):

            entities["investment_objective"] = (
                fund["investment_objective"]
            )
            
        if entities["investment_objective"] is None:

            nippon_match = re.search(
                r"Type of Scheme\s+(An open ended.*?)(?:Current Investment Philosophy|Date of Allotment)",
                text,
                re.DOTALL
            )

            if nippon_match:

                entities["investment_objective"] = re.sub(
                    r"\s+",
                    " ",
                    nippon_match.group(1)
        ).strip()

        # --------------------------
        # Top Holdings
        # --------------------------

        holding_matches = re.findall(
            r"([A-Za-z0-9&().,'\-\s]+(?:Limited|Ltd\.?))\s+.*?(\d+\.\d+)(?!\d)",
            text,
            re.DOTALL
        )

        for company, percentage in holding_matches[:10]:

            entities["top_holdings"].append(
                {
                    "company": re.sub(
                        r'\s+',
                        ' ',
                        company
                    ).strip(),

                    "percentage": percentage + "%"
                }
            )


        dataset.append(entities)

# Save JSON
with open(
    output_path,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        dataset,
        f,
        indent=4,
        ensure_ascii=False
    )

print("\nSaved dataset!")

print(f"\nGenerated {len(dataset)} examples.")


