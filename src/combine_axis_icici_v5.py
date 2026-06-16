import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

axis_path = BASE_DIR / "processed" / "spacy_training_axis_v4.json"

icici_path = BASE_DIR / "processed" / "spacy_training_icici_001_v2.json"

output_path = BASE_DIR / "processed" / "spacy_training_data_v5.json"


with open(axis_path, encoding="utf-8") as f:
    axis_data = json.load(f)

with open(icici_path, encoding="utf-8") as f:
    icici_data = json.load(f)


combined = axis_data + icici_data


with open(output_path, "w", encoding="utf-8") as f:
    json.dump(
        combined,
        f,
        indent=2,
        ensure_ascii=False,
    )


print(f"Axis examples: {len(axis_data)}")
print(f"ICICI examples: {len(icici_data)}")
print(f"Total examples: {len(combined)}")