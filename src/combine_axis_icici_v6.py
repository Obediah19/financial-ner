import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Paths to input files
v5_path = BASE_DIR / "processed" / "spacy_training_data_v5.json"
icici_002_path = BASE_DIR / "processed" / "spacy_training_icici_002.json"
icici_003_path = BASE_DIR / "processed" / "spacy_training_icici_003.json"
icici_004_path = BASE_DIR / "processed" / "spacy_training_icici_004.json"

output_path = BASE_DIR / "processed" / "spacy_training_data_v6.json"

with open(v5_path, encoding="utf-8") as f:
    v5_data = json.load(f)

with open(icici_002_path, encoding="utf-8") as f:
    icici_002_data = json.load(f)

with open(icici_003_path, encoding="utf-8") as f:
    icici_003_data = json.load(f)

with open(icici_004_path, encoding="utf-8") as f:
    icici_004_data = json.load(f)

# Combine datasets
combined = v5_data + icici_002_data + icici_003_data + icici_004_data

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(
        combined,
        f,
        indent=2,
        ensure_ascii=False,
    )

print(f"V5 examples: {len(v5_data)}")
print(f"ICICI_002 examples: {len(icici_002_data)}")
print(f"ICICI_003 examples: {len(icici_003_data)}")
print(f"ICICI_004 examples: {len(icici_004_data)}")
print(f"Total examples saved to V6: {len(combined)}")
