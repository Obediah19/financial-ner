import spacy
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

model_path = BASE_DIR / "training" / "model-best"

nlp = spacy.load(model_path)

text = """
The portfolio of Axis Bluechip Fund consists of
Infosys Limited 5.42%, HDFC Bank Limited 7.31%
and Bajaj Finance Limited 2.67%.
"""

doc = nlp(text)

print("\nEntities found:\n")

for ent in doc.ents:
    print(
        ent.text,
        "->",
        ent.label_
    )