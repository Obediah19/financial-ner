import fitz
import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Reconfigure stdout to prevent encoding errors
sys.stdout.reconfigure(encoding='utf-8')

pdf_path = BASE_DIR / "raw" / "factsheets" / "icici" / "ICICI_002.pdf"
toc_path = BASE_DIR / "processed" / "icici_002_toc.json"
output_path = BASE_DIR / "processed" / "spacy_training_icici_002.json"

doc = fitz.open(pdf_path)

with open(toc_path, encoding="utf-8") as f:
    funds = json.load(f)

training_data = []

print(f"Processing {len(funds)} funds...")

for fund in funds:
    try:
        text = doc.load_page(fund["page"]).get_text("text")
    except Exception as e:
        print(f"Skipped page {fund['page']}: {e}")
        continue

    lines = [line.strip() for line in text.splitlines()]
    
    line_positions = []
    current_idx = 0
    for line in lines:
        if not line:
            line_positions.append((-1, -1))
            continue
        idx = text.find(line, current_idx)
        if idx != -1:
            line_positions.append((idx, idx + len(line)))
            current_idx = idx + len(line)
        else:
            line_positions.append((-1, -1))

    entities = []

    for i, line in enumerate(lines):
        company_match = re.match(
            r"^[•]?\s*([A-Za-z0-9&().,'\- ]+(?:Ltd\.?|Limited))$",
            line
        )

        if not company_match:
            continue

        company = company_match.group(1).strip()
        
        if not company or company[0].islower() or company[0] == '(' or company[0] == ')':
            continue

        company_lower = company.lower()
        if company_lower.startswith("of ") or company_lower.startswith("and "):
            continue

        bad_companies = {
            "company ltd",
            "corporation ltd",
            "india ltd",
            "zone ltd",
            "economic zone ltd",
            "services ltd",
            "insurance company ltd",
            "chemicals ltd",
            "international ltd",
            "finance company ltd",
        }

        if company.rstrip(".").strip().lower() in bad_companies:
            continue

        comp_line_start, comp_line_end = line_positions[i]
        if comp_line_start == -1:
            continue
        company_start = comp_line_start + line.find(company)
        company_end = company_start + len(company)

        percentage = None
        pct_start = -1
        for j in range(i + 1, min(i + 5, len(lines))):
            pct_match = re.search(r"(\d+\.\d+%)", lines[j])
            if pct_match:
                percentage = pct_match.group(1)
                pct_line_start, pct_line_end = line_positions[j]
                if pct_line_start != -1:
                    pct_start = pct_line_start + lines[j].find(percentage)
                break

        if not percentage or pct_start == -1:
            continue

        entities.append((company_start, company_end, "COMPANY"))
        entities.append((pct_start, pct_start + len(percentage), "PERCENTAGE"))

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
