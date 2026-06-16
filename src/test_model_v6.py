from pathlib import Path
import fitz
import spacy

BASE_DIR = Path(__file__).resolve().parent.parent

nlp = spacy.load(BASE_DIR / "models" / "financial_ner_v6")

pdf = fitz.open(BASE_DIR / "raw" / "factsheets" / "icici" / "ICICI_001.pdf")

page = pdf.load_page(53)      # holdings page from your earlier tests

text = page.get_text("text")

doc = nlp(text)

for ent in doc.ents:
    if ent.label_ in ["COMPANY", "PERCENTAGE"]:
        print(ent.text, "->", ent.label_)