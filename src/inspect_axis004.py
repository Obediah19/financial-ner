import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

path = BASE_DIR / "processed" / "spacy_training_axis_004.json"

with open(path, encoding="utf-8") as f:
    data = json.load(f)

bad_found = False

for text, annotations in data:

    for start, end, label in annotations["entities"]:

        entity = text[start:end]

        if entity in ["Company Ltd", "Ltd"]:

            bad_found = True

            print("\nBAD ENTITY:", repr(entity))

            print("\nContext:\n")

            print(text[max(0, start-200):min(len(text), end+200)])

            print("\n" + "="*80)

if not bad_found:

    print("No bad entities found.")