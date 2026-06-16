import fitz
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

pdf_path = (
    BASE_DIR
    / "raw"
    / "factsheets"
    / "hdfc"
    / "HDFC_002.pdf"
)

doc = fitz.open(pdf_path)

for i in range(15):

    text = doc.load_page(i).get_text("text")

    if "CONTENTS" in text.upper():

        print("\nFOUND CONTENTS ON PAGE:", i + 1)

        print("=" * 80)

        print(text)

        print("=" * 80)