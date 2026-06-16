import json
import spacy
from pathlib import Path
from spacy.tokens import DocBin

BASE_DIR = Path(__file__).resolve().parent.parent

nlp = spacy.blank("en")

for split in ["train", "dev", "test"]:

    input_path = BASE_DIR / "processed" / f"{split}.json"

    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    doc_bin = DocBin()

    skipped = 0

    for text, annotations in data:

        doc = nlp.make_doc(text)

        ents = []

        for start, end, label in annotations["entities"]:

            span = doc.char_span(
                start,
                end,
                label=label,
                alignment_mode="contract"
            )

            if span is None:
                skipped += 1
                continue

            ents.append(span)

        doc.ents = ents

        doc_bin.add(doc)

    output_path = BASE_DIR / "processed" / f"{split}.spacy"

    doc_bin.to_disk(output_path)

    print(
        f"{split}: saved {len(data)} docs "
        f"(skipped spans: {skipped})"
    )