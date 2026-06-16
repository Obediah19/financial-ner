import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

combined = []

files = [
    "spacy_training_axis_001.json",
    "spacy_training_axis_002.json",
    "spacy_training_axis_003.json",
]

for file in files:

    path = BASE_DIR / "processed" / file

    with open(path, encoding="utf-8") as f:

        combined.extend(json.load(f))

output = BASE_DIR / "processed" / "spacy_training_axis_v3.json"

with open(output, "w", encoding="utf-8") as f:

    json.dump(
        combined,
        f,
        indent=4,
        ensure_ascii=False
    )

print("Saved", len(combined), "examples")