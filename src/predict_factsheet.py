import json
import fitz
import spacy
import sys

from pathlib import Path
from collections import defaultdict

MODEL_PATH = "../training_v9/model-best"

print("Loading V9 model...")
nlp = spacy.load(MODEL_PATH)

# allow large documents
nlp.max_length = 10_000_000


def extract_pdf_text(pdf_path):
    doc = fitz.open(pdf_path)

    pages = []

    for page in doc:
        pages.append(page.get_text("text"))

    return "\n".join(pages)


def run_ner(text):

    entities = []

    chunk_size = 500000

    for start in range(0, len(text), chunk_size):

        chunk = text[start:start + chunk_size]

        doc = nlp(chunk)

        for ent in doc.ents:

            entities.append({
                "text": ent.text.strip(),
                "label": ent.label_,
                "start": ent.start_char + start,
                "end": ent.end_char + start
            })

    return entities


def extract_amc(entities):

    counts = defaultdict(int)

    for ent in entities:

        if ent["label"] == "AMC":
            counts[ent["text"]] += 1

    if not counts:
        return None

    return max(counts, key=counts.get)


def extract_funds(entities):

    funds = []
    seen = set()

    for ent in entities:

        if ent["label"] != "FUND":
            continue

        fund = ent["text"].strip()

        if fund not in seen:
            seen.add(fund)
            funds.append(fund)

    return funds


def extract_holdings(entities):

    companies = []
    sectors = []
    percentages = []

    for ent in entities:

        if ent["label"] == "COMPANY":
            companies.append(ent["text"])

        elif ent["label"] == "SECTOR":
            sectors.append(ent["text"])

        elif ent["label"] == "PERCENTAGE":
            percentages.append(ent["text"])

    holdings = []

    n = min(
        len(companies),
        len(sectors),
        len(percentages)
    )

    for i in range(n):

        holdings.append({
            "company": companies[i],
            "sector": sectors[i],
            "percentage": percentages[i]
        })

    return holdings


def build_factsheet(entities):

    return {
        "amc": extract_amc(entities),
        "funds": extract_funds(entities),
        "holdings": extract_holdings(entities)
    }


def print_summary(result):

    print("\n========== FACTSHEET SUMMARY ==========")

    print(f"AMC: {result['amc']}")

    print(f"\nFunds detected: {len(result['funds'])}")

    for fund in result["funds"][:10]:
        print(f"  - {fund}")

    if len(result["funds"]) > 10:
        print("  ...")

    print(f"\nHoldings detected: {len(result['holdings'])}")

    for holding in result["holdings"][:10]:
        print(
            f"  {holding['company']} | "
            f"{holding['sector']} | "
            f"{holding['percentage']}"
        )

    if len(result["holdings"]) > 10:
        print("  ...")


def main():

    if len(sys.argv) != 2:

        print(
            "\nUsage:\n"
            "py predict_factsheet.py file.pdf\n"
        )
        return

    pdf_path = Path(sys.argv[1])

    if not pdf_path.exists():
        print(f"File not found: {pdf_path}")
        return

    print(f"\nLoading PDF: {pdf_path}")

    text = extract_pdf_text(pdf_path)

    print(f"Characters extracted: {len(text):,}")

    print("Running NER...")

    entities = run_ner(text)

    print(f"Entities detected: {len(entities):,}")

    print("Building factsheet structure...")

    result = build_factsheet(entities)

    output_path = pdf_path.with_suffix(".factsheet.json")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            result,
            f,
            indent=2,
            ensure_ascii=False
        )

    print_summary(result)

    print(f"\nSaved to:\n{output_path}")


if __name__ == "__main__":
    main()