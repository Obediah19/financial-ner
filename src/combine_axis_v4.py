import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

v3_path = BASE_DIR / "processed" / "spacy_training_axis_v3.json"

axis004_path = BASE_DIR / "processed" / "spacy_training_axis_004.json"

output_path = BASE_DIR / "processed" / "spacy_training_axis_v4.json"


with open(v3_path, encoding="utf-8") as f:
    v3 = json.load(f)

with open(axis004_path, encoding="utf-8") as f:
    axis004 = json.load(f)


combined = v3 + axis004


with open(output_path, "w", encoding="utf-8") as f:
    json.dump(
        combined,
        f,
        indent=4,
        ensure_ascii=False
    )


print("V3 examples:", len(v3))
print("AXIS_004 examples:", len(axis004))
print("Total examples:", len(combined))