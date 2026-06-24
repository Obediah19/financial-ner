import sys
import json
from pathlib import Path

import fitz
import spacy


MODEL_PATH = Path("../training_v9/model-best")


def extract_text_from_pdf(pdf_path):
    doc = fitz.open(pdf_path)

    pages = []

    for page in doc:
        pages.append(page.get_text("text"))

    return "\n".join(pages)


def run_ner(text):
    nlp = spacy.load(MODEL_PATH)

    chunk_size = 200000

    entities = []

    for start in range(0, len(text), chunk_size):
        chunk = text[start:start + chunk_size]

        doc = nlp(chunk)

        for ent in doc.ents:
            entities.append(
                {
                    "text": ent.text,
                    "label": ent.label_,
                    "start": ent.start_char + start,
                    "end": ent.end_char + start,
                }
            )

    return entities


def group_entities(entities):
    grouped = {
        "AMC": [],
        "FUND": [],
        "COMPANY": [],
        "SECTOR": [],
        "PERCENTAGE": [],
    }

    for ent in entities:
        label = ent["label"]

        if label in grouped:
            grouped[label].append(ent["text"])

    for label in grouped:
        grouped[label] = list(dict.fromkeys(grouped[label]))

    return grouped


def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("py predict.py <pdf_path>")
        return

    pdf_path = Path(sys.argv[1])

    if not pdf_path.exists():
        print(f"File not found: {pdf_path}")
        return

    print(f"Loading PDF: {pdf_path}")

    text = extract_text_from_pdf(pdf_path)

    print(f"Characters extracted: {len(text):,}")

    entities = run_ner(text)

    print(f"Entities detected: {len(entities):,}")

    grouped = group_entities(entities)

    output = {
        "file": str(pdf_path),
        "entity_counts": {
            k: len(v)
            for k, v in grouped.items()
        },
        "entities": grouped,
    }

    output_path = pdf_path.with_suffix(".predictions.json")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            output,
            f,
            indent=2,
            ensure_ascii=False
        )

    print("\n=== ENTITY COUNTS ===")

    for label, values in grouped.items():
        print(f"{label:12s}: {len(values)}")

    print("\nSaved predictions to:")
    print(output_path)


if __name__ == "__main__":
    main()