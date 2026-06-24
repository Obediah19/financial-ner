import json
from pathlib import Path

base = Path("../processed")

files = [
    "spacy_training_data_v9.json",
    "train_v9.json",
    "dev_v9.json",
    "test_v9.json"
]

for fname in files:

    path = base / fname

    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    fixed = 0

    for text, ann in data:

        new_entities = []

        for s, e, l in ann["entities"]:

            orig_s = s
            orig_e = e

            while s < e and text[s].isspace():
                s += 1

            while e > s and text[e - 1].isspace():
                e -= 1

            if s != orig_s or e != orig_e:
                fixed += 1

            new_entities.append((s, e, l))

        ann["entities"] = new_entities

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

    print(f"{fname}: fixed {fixed} spans")

print("Done")