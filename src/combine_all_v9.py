import json
import random
import spacy
from pathlib import Path
from spacy.tokens import DocBin
from collections import Counter

# Set random seed for reproducibility
random.seed(42)

BASE_DIR = Path(__file__).resolve().parent.parent
processed_dir = BASE_DIR / "processed"
reports_dir = BASE_DIR / "reports"

def main():
    print("Starting V9 Consolidated Dataset Generation...")
    
    # 1. Load V8A (Axis + ICICI)
    v8a_path = processed_dir / "spacy_training_data_v8a.json"
    if not v8a_path.exists():
        print(f"Error: V8A dataset not found at {v8a_path}")
        return
    with open(v8a_path, "r", encoding="utf-8") as f:
        v8a_data = json.load(f)
    print(f"Loaded Axis + ICICI (V8A): {len(v8a_data)} examples.")
    
    # 2. Load HDFC (001 - 004)
    hdfc_data = []
    for j in [1, 2, 3, 4]:
        p = processed_dir / f"spacy_training_hdfc_00{j}.json"
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                hdfc_data.extend(json.load(f))
    print(f"Loaded HDFC (001-004): {len(hdfc_data)} examples.")
    
    # 3. Load SBI (001 - 004)
    sbi_data = []
    for j in [1, 2, 3, 4]:
        p = processed_dir / f"spacy_training_sbi_00{j}.json"
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                sbi_data.extend(json.load(f))
    print(f"Loaded SBI (001-004): {len(sbi_data)} examples.")
    
    # 4. Load Nippon (001 - 004)
    nippon_data = []
    for j in [1, 2, 3, 4]:
        p = processed_dir / f"spacy_training_nippon_00{j}.json"
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                nippon_data.extend(json.load(f))
    print(f"Loaded Nippon (001-004): {len(nippon_data)} examples.")
    
    # Combine all
    combined_data = v8a_data + hdfc_data + sbi_data + nippon_data
    total_examples = len(combined_data)
    print(f"Combined Master V9 size: {total_examples} examples.")
    
    # Save combined master JSON
    master_path = processed_dir / "spacy_training_data_v9.json"
    with open(master_path, "w", encoding="utf-8") as f:
        json.dump(combined_data, f, indent=2, ensure_ascii=False)
    print(f"Saved master dataset to {master_path.name}")
    
    # Shuffle and split (80/10/10)
    shuffled_data = list(combined_data)
    random.shuffle(shuffled_data)
    
    train_end = int(total_examples * 0.80)
    dev_end = int(total_examples * 0.90)
    
    train_split = shuffled_data[:train_end]
    dev_split = shuffled_data[train_end:dev_end]
    test_split = shuffled_data[dev_end:]
    
    print(f"Splits created: Train={len(train_split)}, Dev={len(dev_split)}, Test={len(test_split)}")
    
    # Save JSON splits
    splits = [
        ("train_v9", train_split),
        ("dev_v9", dev_split),
        ("test_v9", test_split)
    ]
    
    nlp = spacy.blank("en")
    entity_counts = Counter()
    skipped_spans_total = 0
    
    for name, dataset in splits:
        json_path = processed_dir / f"{name}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(dataset, f, indent=2, ensure_ascii=False)
            
        # Convert to binary .spacy
        spacy_path = processed_dir / f"{name}.spacy"
        doc_bin = DocBin()
        skipped_in_split = 0
        
        for text, annotations in dataset:
            doc = nlp.make_doc(text)
            ents = []
            for start, end, label in annotations.get("entities", []):
                entity_counts[label] += 1
                span = doc.char_span(start, end, label=label, alignment_mode="contract")
                if span is None:
                    skipped_in_split += 1
                    continue
                ents.append(span)
            doc.ents = ents
            doc_bin.add(doc)
            
        doc_bin.to_disk(spacy_path)
        skipped_spans_total += skipped_in_split
        print(f"Saved {name}.spacy ({len(dataset)} examples, skipped spans: {skipped_in_split})")
        
    # Generate Consolidation Report
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_file = reports_dir / "v9_consolidation_report.txt"
    
    with open(report_file, "w", encoding="utf-8") as rf:
        rf.write("V9 Consolidated Dataset Generation & Split Report\n")
        rf.write("="*60 + "\n\n")
        rf.write(f"Total Combined Examples: {total_examples}\n\n")
        rf.write("Source AMC Distributions:\n")
        rf.write(f"  - Axis & ICICI (V8A): {len(v8a_data)} examples\n")
        rf.write(f"  - HDFC:               {len(hdfc_data)} examples\n")
        rf.write(f"  - SBI:                {len(sbi_data)} examples\n")
        rf.write(f"  - Nippon India:       {len(nippon_data)} examples\n\n")
        rf.write("Data splits (80 / 10 / 10):\n")
        rf.write(f"  - train_v9.json:      {len(train_split)} examples\n")
        rf.write(f"  - dev_v9.json:        {len(dev_split)} examples\n")
        rf.write(f"  - test_v9.json:       {len(test_split)} examples\n\n")
        rf.write("Entity counts across splits:\n")
        for ent, count in entity_counts.most_common():
            rf.write(f"  - {ent:12s}: {count:6d}\n")
        rf.write(f"\nTotal skipped/invalid character alignment spans: {skipped_spans_total}\n")
        
    print(f"Saved consolidation report to {report_file.name}")
    print("V9 Consolidation completed successfully!")

if __name__ == "__main__":
    main()
