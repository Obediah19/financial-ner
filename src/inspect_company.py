import json

d = json.load(
    open(
        "../processed/spacy_training_data_v2.json",
        encoding="utf-8"
    )
)

for text, ann in d:

    for start, end, label in ann["entities"]:

        if label == "COMPANY":

            ent = text[start:end]

            if ent in (
                "Company Ltd",
                "Company Limited",
                "Limited",
                "Ltd"
            ):

                print("\nBAD ENTITY:", repr(ent))

                print("\nContext:\n")

                print(w
                    text[
                        max(0, start - 200):
                        min(len(text), end + 200)
                    ]
                )

                print("\n" + "=" * 80)