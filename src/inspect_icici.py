import json

with open(
    "../processed/spacy_training_icici_001.json",
    encoding="utf-8",
) as f:

    data = json.load(f)

for text, ann in data:

    for start, end, label in ann["entities"]:

        entity = text[start:end]

        if label == "COMPANY":

            print(entity)
            