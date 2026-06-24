import json
import re
import sys
from pathlib import Path
import spacy
from spacy.tokens import DocBin

# Reconfigure stdout to prevent encoding errors on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent.parent

def build_ontologies(processed_dir):
    print("Building FUND and AMC ontologies from TOC files...")
    toc_filenames = [
        "axis_001_toc.json", "axis_002_toc.json", "axis_003_toc.json", "axis_004_toc.json",
        "icici_001_toc.json", "icici_002_toc.json", "icici_003_toc.json", "icici_004_toc.json"
    ]
    
    funds = set()
    amcs = {"Axis", "ICICI Prudential"}  # Default target AMCs
    
    for fname in toc_filenames:
        path = processed_dir / fname
        if not path.exists():
            print(f"Warning: TOC file {fname} not found, skipping.")
            continue
            
        with open(path, "r", encoding="utf-8") as f:
            toc_data = json.load(f)
            
        for fund in toc_data:
            fund_name = fund.get("fund_name")
            if fund_name:
                cleaned_name = " ".join(fund_name.split()).strip()
                funds.add(cleaned_name)
                
                # Derive AMC
                if cleaned_name.lower().startswith("axis"):
                    amcs.add("Axis")
                elif cleaned_name.lower().startswith("icici prudential"):
                    amcs.add("ICICI Prudential")
                    
    print(f"Compiled ontology: {len(funds)} funds, {len(amcs)} AMCs.")
    return sorted(list(funds)), sorted(list(amcs))

def has_overlap(start, end, accepted_spans):
    for a_start, a_end in accepted_spans:
        if max(start, a_start) < min(end, a_end):
            return True
    return False

def annotate_fund_amc(data, funds, amcs):
    annotated_data = []
    
    for text, annotations in data:
        existing_ents = annotations.get("entities", [])
        accepted_spans = [(start, end) for start, end, label in existing_ents]
        new_ents = list(existing_ents)
        
        # 1. Match FUND entities
        fund_candidates = []
        for fund in funds:
            pattern = ""
            if fund[0].isalnum():
                pattern += r"\b"
            pattern += re.escape(fund)
            if fund[-1].isalnum():
                pattern += r"\b"
                
            for m in re.finditer(pattern, text, re.IGNORECASE):
                fund_candidates.append((m.start(), m.end(), "FUND"))
                
        # Sort candidates by length descending to prefer longer matches
        fund_candidates = sorted(fund_candidates, key=lambda x: x[1] - x[0], reverse=True)
        for start, end, label in fund_candidates:
            if not has_overlap(start, end, accepted_spans):
                new_ents.append([start, end, label])
                accepted_spans.append((start, end))
                
        # 2. Match AMC entities
        amc_candidates = []
        for amc in amcs:
            pattern = ""
            if amc[0].isalnum():
                pattern += r"\b"
            pattern += re.escape(amc)
            if amc[-1].isalnum():
                pattern += r"\b"
                
            for m in re.finditer(pattern, text, re.IGNORECASE):
                amc_candidates.append((m.start(), m.end(), "AMC"))
                
        amc_candidates = sorted(amc_candidates, key=lambda x: x[1] - x[0], reverse=True)
        for start, end, label in amc_candidates:
            if not has_overlap(start, end, accepted_spans):
                new_ents.append([start, end, label])
                accepted_spans.append((start, end))
                
        # Sort all final entities by start position
        new_ents = sorted(new_ents, key=lambda x: x[0])
        annotated_data.append((text, {"entities": new_ents}))
        
    return annotated_data

def convert_to_spacy(json_path, spacy_path):
    nlp = spacy.blank("en")
    with open(json_path, "r", encoding="utf-8") as f:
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
    
    # Compile Ontologies
    funds, amcs = build_ontologies(processed_dir)
    
    # Save ontologies
    with open(processed_dir / "fund_ontology.json", "w", encoding="utf-8") as f:
        json.dump(funds, f, indent=2, ensure_ascii=False)
    with open(processed_dir / "amc_ontology.json", "w", encoding="utf-8") as f:
        json.dump(amcs, f, indent=2, ensure_ascii=False)
        
    splits = ["train", "dev", "test"]
    for split in splits:
        v7_json_path = processed_dir / f"{split}_v7.json"
        v8a_json_path = processed_dir / f"{split}_v8a.json"
        v8a_spacy_path = processed_dir / f"{split}_v8a.spacy"
        
        if not v7_json_path.exists():
            print(f"Warning: {v7_json_path.name} not found, skipping split.")
            continue
            
        with open(v7_json_path, "r", encoding="utf-8") as f:
            v7_data = json.load(f)
            
        annotated = annotate_fund_amc(v7_data, funds, amcs)
        
        with open(v8a_json_path, "w", encoding="utf-8") as f:
            json.dump(annotated, f, indent=2, ensure_ascii=False)
        print(f"Generated {v8a_json_path.name} with {len(annotated)} examples.")
        
        convert_to_spacy(v8a_json_path, v8a_spacy_path)
        
    # Process Master dataset
    master_v7_path = processed_dir / "spacy_training_data_v7.json"
    master_v8a_path = processed_dir / "spacy_training_data_v8a.json"
    if master_v7_path.exists():
        with open(master_v7_path, "r", encoding="utf-8") as f:
            master_v7_data = json.load(f)
            
        master_annotated = annotate_fund_amc(master_v7_data, funds, amcs)
        with open(master_v8a_path, "w", encoding="utf-8") as f:
            json.dump(master_annotated, f, indent=2, ensure_ascii=False)
        print(f"Generated master dataset {master_v8a_path.name} with {len(master_annotated)} examples.")

if __name__ == "__main__":
    main()
