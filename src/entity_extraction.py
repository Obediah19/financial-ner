import fitz
import re
import json
from pathlib import Path

# ----------------------------
# Locate PDF
# ----------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

pdf_path = BASE_DIR / "raw" / "factsheets" / "AXIS_001.pdf"

print("Using:", pdf_path)

# ----------------------------
# Open PDF
# ----------------------------

doc = fitz.open(pdf_path)

# PDF PAGE 9 → page index 8
page = doc.load_page(8)

text = page.get_text("text")

import re

text = re.sub(r'\s+', ' ', text)

# ----------------------------
# Store entities
# ----------------------------

entities = {
    "FUND_NAME": None,
    "INVESTMENT_OBJECTIVE": None,
    "TOP_HOLDINGS": []
}

# ----------------------------
# FUND NAME
# ----------------------------

fund_match = re.search(
    r'([A-Z\s&\-]+FUND)',
    text
)

if fund_match:
    entities["FUND_NAME"] = fund_match.group(1).strip()

# ----------------------------
# INVESTMENT OBJECTIVE
# ----------------------------

objective_match = re.search(
    r'INVESTMENT OBJECTIVE:\s*(.*?)\s*Please refer',
    text,
    re.DOTALL
)

if objective_match:
    entities["INVESTMENT_OBJECTIVE"] = (
        re.sub(
            r'\s+',
            ' ',
            objective_match.group(1)
        ).strip()
    )

# ----------------------------
# TOP HOLDINGS
# ----------------------------

holding_matches = re.findall(
    r"([A-Za-z0-9&().,'\-\s]+(?:Limited|Ltd))\s+.*?(\d+\.\d+%)",
    text,
    re.DOTALL
)

for company, percent in holding_matches[:10]:

    entities["TOP_HOLDINGS"].append(
        {
            "company": re.sub(
                r'\s+',
                ' ',
                company
            ).strip(),
            "percentage": percent
        }
    )

# ----------------------------
# Output
# ----------------------------

print("\nEXTRACTED ENTITIES:\n")

print(
    json.dumps(
        entities,
        indent=4,
        ensure_ascii=False
    )
)