import fitz
import spacy
import json

# Load trained model
nlp = spacy.load("../training_v2_clean/model-best")

# Load TOC
funds = json.load(
    open(
        "../processed/axis_002_toc.json",
        encoding="utf-8"
    )
)

# Open PDF
doc = fitz.open(
    "../raw/factsheets/axis/AXIS_002.pdf"
)

# Test first 5 funds
for fund in funds[:5]:

    page = fund["page"] - 1

    text = doc.load_page(page).get_text("text")

    print("\n" + "=" * 80)
    print(fund["fund_name"])
    print("=" * 80)

    doc_spacy = nlp(text)

    entities = [
        (ent.text, ent.label_)
        for ent in doc_spacy.ents
    ]

    for entity, label in entities:

        print(f"{entity} -> {label}")

    print(
        "\nTotal entities:",
        len(entities)
    )