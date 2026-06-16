import spacy
import fitz

nlp = spacy.load("../training_v2/model-best")

doc_pdf = fitz.open(
    "../raw/factsheets/axis/AXIS_002.pdf"
)

text = doc_pdf.load_page(7).get_text("text")

doc = nlp(text)

print("\nEntities found:\n")

for ent in doc.ents:
    print(
        ent.text,
        "->",
        ent.label_
    )