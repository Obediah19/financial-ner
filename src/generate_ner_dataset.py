import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

input_path = BASE_DIR / "processed" / "gold_dataset.json"
output_path = BASE_DIR / "processed" / "ner_sentences.json"

with open(input_path, "r", encoding="utf-8") as f:
    data = json.load(f)

ner_data = []

for item in data:

    sentence = f"{item['fund_name']} has "

    holdings = []

    for holding in item["top_holdings"]:

        holdings.append(
            f"{holding['company']} ({holding['percentage']})"
        )

    sentence += ", ".join(holdings) + " among its top holdings."

    ner_data.append(
        {
            "text": sentence,
            "fund_name": item["fund_name"],
            "companies": [
                h["company"]
                for h in item["top_holdings"]
            ],
            "percentages": [
                h["percentage"]
                for h in item["top_holdings"]
            ]
        }
    )

with open(output_path, "w", encoding="utf-8") as f:

    json.dump(
        ner_data,
        f,
        indent=4,
        ensure_ascii=False
    )

print(f"Saved {len(ner_data)} NER examples.")
print("Output:", output_path)
print("\nExample:\n")
print(ner_data[0]["text"])