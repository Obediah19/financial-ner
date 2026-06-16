import fitz
import json

doc = fitz.open("../raw/factsheets/axis/AXIS_001.pdf")

with open("../processed/axis_001_toc.json", encoding="utf-8") as f:
    funds = json.load(f)

fund = funds[0]   # Axis Large Cap Fund

text = doc.load_page(
    fund["page"] - 1
).get_text("text")

lines = [
    line.strip()
    for line in text.splitlines()
    if line.strip()
]

for i, line in enumerate(lines[:150]):
    print(f"{i:03d}: {repr(line)}")