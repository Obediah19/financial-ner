import json
import re
import sys
import random
from pathlib import Path
import spacy
from spacy.tokens import DocBin

# Reconfigure stdout to prevent encoding errors on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent.parent
random.seed(42)

def extract_ontology(source_path):
    print("Building sector ontology from source dataset...")
    if not source_path.exists():
        print(f"Error: Source file {source_path} not found.")
        sys.exit(1)

    with open(source_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Keywords/phrases to filter out credit ratings and layout noise
    rating_keywords = {
        "crisil", "icra", "care", "ind", "fitch", "sov", "sovereign", 
        "rating", "profile", "issuer", "rating profile"
    }
    blocklist = {
        "futures", "debt less than", "option", "options", "reit", "reits", 
        "invit", "invits", "mutual fund", "net current assets", 
        "total net assets", "grand total", "value less than", 
        "short term", "long term", "equity less than", "debt holding", "preference shares"
    }

    ontology = set()
    for text, annotations in data:
        ents = sorted(annotations.get("entities", []), key=lambda x: x[0])
        for i in range(len(ents) - 1):
            e1, e2 = ents[i], ents[i+1]
            if e1[2] == "COMPANY" and e2[2] == "PERCENTAGE":
                # Ensure they are within a reasonable distance (e.g. 150 characters)
                if e2[0] - e1[1] > 150:
                    continue
                
                sub = text[e1[1]:e2[0]]
                sub_clean = " ".join(sub.split()).strip()
                # Remove leading/trailing formatting bullets and spaces
                sub_clean = re.sub(r"^[•\-\s#]+", "", sub_clean).strip()
                
                if not sub_clean:
                    continue
                if any(kw in sub_clean.lower() for kw in rating_keywords):
                    continue
                if any(bl in sub_clean.lower() for bl in blocklist):
                    continue
                if re.search(r"^\d", sub_clean):  # skips strings starting with digits
                    continue
                if len(sub_clean) < 3:
                    continue
                
                ontology.add(sub_clean)

    print(f"Extracted {len(ontology)} unique sector names.")
    return sorted(list(ontology))

def has_overlap(start, end, accepted_spans):
    for a_start, a_end in accepted_spans:
        if max(start, a_start) < min(end, a_end):
            return True
    return False

def annotate_sectors(data, ontology):
    annotated_data = []
    
    for text, annotations in data:
        existing_ents = annotations.get("entities", [])
        accepted_spans = [(start, end) for start, end, label in existing_ents]
        new_ents = list(existing_ents)
        
        # Collect all candidate matches for any sector in ontology
        candidates = []
        for sector in ontology:
            # Match case-insensitively, requiring word boundaries only on alphanumeric endpoints
            pattern = ""
            if sector[0].isalnum():
                pattern += r"\b"
            pattern += re.escape(sector)
            if sector[-1].isalnum():
                pattern += r"\b"
            
            for m in re.finditer(pattern, text, re.IGNORECASE):
                candidates.append((m.start(), m.end(), text[m.start():m.end()]))
        
        # Sort candidates by length descending to prefer longer matches (e.g. "Auto Components" over "Auto")
        candidates = sorted(candidates, key=lambda x: x[1] - x[0], reverse=True)
        
        for start, end, matched_text in candidates:
            if not has_overlap(start, end, accepted_spans):
                new_ents.append([start, end, "SECTOR"])
                accepted_spans.append((start, end))
        
        # Sort all entities by start index
        new_ents = sorted(new_ents, key=lambda x: x[0])
        annotated_data.append((text, {"entities": new_ents}))
        
    return annotated_data

def convert_to_spacy(json_path, spacy_path):
    print(f"Converting {json_path.name} to SpaCy binary format...")
    nlp = spacy.blank("en")
    
    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)
        
    doc_bin = DocBin()
    skipped = 0
    
    for text, annotations in data:
        doc = nlp.make_doc(text)
        ents = []
        for start, end, label in annotations["entities"]:
            span = doc.char_span(start, end, label=label, alignment_mode="contract")
            if span is None:
                skipped += 1
                continue
            ents.append(span)
        doc.ents = ents
        doc_bin.add(doc)
        
    doc_bin.to_disk(spacy_path)
    print(f"Saved {len(data)} docs to {spacy_path.name} (skipped spans: {skipped})")

def main():
    processed_dir = BASE_DIR / "processed"
    v6_master_path = processed_dir / "spacy_training_data_v6.json"
    
    # 1. Extract Sector Ontology
    ontology = extract_ontology(v6_master_path)
    ontology_path = processed_dir / "sector_ontology.json"
    with open(ontology_path, "w", encoding="utf-8") as f:
        json.dump(ontology, f, indent=2, ensure_ascii=False)
    print(f"Saved sector ontology to {ontology_path.name}")
    
    # 2. Annotate all splits
    splits = ["train", "dev", "test"]
    for split in splits:
        input_json_path = processed_dir / f"{split}_v6.json"
        output_json_path = processed_dir / f"{split}_v7.json"
        output_spacy_path = processed_dir / f"{split}_v7.spacy"
        
        if not input_json_path.exists():
            print(f"Warning: {input_json_path.name} not found, skipping split.")
            continue
            
        with open(input_json_path, "r", encoding="utf-8") as f:
            split_data = json.load(f)
            
        annotated_split = annotate_sectors(split_data, ontology)
        
        with open(output_json_path, "w", encoding="utf-8") as f:
            json.dump(annotated_split, f, indent=2, ensure_ascii=False)
        print(f"Generated {output_json_path.name} with {len(annotated_split)} examples.")
        
        # Convert split to spacy binary format
        convert_to_spacy(output_json_path, output_spacy_path)

    # 3. Process the full combined v6 dataset
    if v6_master_path.exists():
        with open(v6_master_path, "r", encoding="utf-8") as f:
            v6_data = json.load(f)
            
        annotated_master = annotate_sectors(v6_data, ontology)
        output_master_path = processed_dir / "spacy_training_data_v7.json"
        
        with open(output_master_path, "w", encoding="utf-8") as f:
            json.dump(annotated_master, f, indent=2, ensure_ascii=False)
        print(f"Generated combined master dataset {output_master_path.name} with {len(annotated_master)} examples.")
        
        # 4. Generate random 25 examples for inspection
        sample = random.sample(annotated_master, min(25, len(annotated_master)))
        sample_path = processed_dir / "spacy_training_data_v7_sample.json"
        with open(sample_path, "w", encoding="utf-8") as f:
            json.dump(sample, f, indent=2, ensure_ascii=False)
        print(f"Generated inspection sample file {sample_path.name} with {len(sample)} examples.")

if __name__ == "__main__":
    main()
