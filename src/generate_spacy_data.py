import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

input_path = BASE_DIR / "processed" / "platinum_dataset.json"
output_path = BASE_DIR / "processed" / "spacy_training_data.json"

with open(input_path, "r", encoding="utf-8") as f:
    data = json.load(f)

training_data = []

for item in data:

    text = f"{item['fund_name']} has "

    holdings = []

    for holding in item["top_holdings"]:

        holdings.append(
            f"{holding['company']} ({holding['percentage']})"
        )

    text += ", ".join(holdings)
    text += " among its top holdings."

    entities = []

    # FUND_NAME
    fund = item["fund_name"]

    start = text.find(fund)

    entities.append(
        (
            start,
            start + len(fund),
            "FUND_NAME"
        )
    )

    # COMPANY + PERCENTAGE
    cursor = 0

    for holding in item["top_holdings"]:

        company = holding["company"]
        percentage = holding["percentage"]

        company_start = text.find(
            company,
            cursor
        )

        if company_start == -1:
            continue

        company_end = (
            company_start + len(company)
        )

        entities.append(
            (
                company_start,
                company_end,
                "COMPANY"
            )
        )

        percentage_start = text.find(
            percentage,
            company_end
        )

        if percentage_start != -1:

            percentage_end = (
                percentage_start + len(percentage)
            )

            entities.append(
                (
                    percentage_start,
                    percentage_end,
                    "PERCENTAGE"
                )
            )

            cursor = percentage_end

        else:

            cursor = company_end

    training_data.append(
        (
            text,
            {
                "entities": entities
            }
        )
    )

with open(
    output_path,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        training_data,
        f,
        indent=4,
        ensure_ascii=False
    )

print(
    "Saved",
    len(training_data),
    "training examples."
)

print("\nExample:\n")

print(training_data[0])