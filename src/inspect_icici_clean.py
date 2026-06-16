import json

with open(
    "../processed/spacy_training_icici_001_v2.json",
    encoding="utf-8"
) as f:
    data = json.load(f)

bad_entities = {
    "Company Ltd.",
    "Company Ltd",
    "Corporation Ltd.",
    "Corporation Ltd",
    "India Ltd.",
    "India Ltd",
    "Zone Ltd.",
    "Zone Ltd",
    "Services Ltd.",
    "Services Ltd",
    "Chemicals Ltd.",
    "Chemicals Ltd",
    "International Ltd.",
    "International Ltd",
}

found = False

for text, ann in data:
    for start, end, label in ann["entities"]:

        entity = text[start:end].strip()

        if label == "COMPANY":

            if entity in bad_entities:
                print(entity)
                found = True

if not found:
    print("No bad entities found.")