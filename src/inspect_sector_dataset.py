import json
import sys
from collections import Counter
from pathlib import Path

# Reconfigure stdout to prevent encoding errors on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent.parent

def validate_and_analyze(dataset_path):
    print(f"\nAnalyzing dataset: {dataset_path.name}...")
    if not dataset_path.exists():
        print(f"Error: {dataset_path.name} does not exist.")
        return None

    with open(dataset_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    total_examples = len(data)
    label_counts = Counter()
    sector_counts = Counter()
    overlaps = []

    for idx, (text, annotations) in enumerate(data):
        ents = annotations.get("entities", [])
        
        # Check for overlaps
        for i in range(len(ents)):
            s1, e1, l1 = ents[i]
            label_counts[l1] += 1
            if l1 == "SECTOR":
                sector_text = text[s1:e1].strip()
                sector_counts[sector_text] += 1
            
            # Compare with all subsequent entities in the same example
            for j in range(i + 1, len(ents)):
                s2, e2, l2 = ents[j]
                if max(s1, s2) < min(e1, e2):
                    overlaps.append({
                        "example_index": idx,
                        "ent1": (s1, e1, l1, text[s1:e1]),
                        "ent2": (s2, e2, l2, text[s2:e2])
                    })

    # Return stats
    return {
        "total_examples": total_examples,
        "label_counts": label_counts,
        "sector_counts": sector_counts,
        "overlaps": overlaps
    }

def print_sample_examples(sample_path, num_examples=5):
    print(f"\nPrinting {num_examples} sample examples from {sample_path.name} for inspection:")
    if not sample_path.exists():
        print(f"Sample file {sample_path} not found.")
        return

    with open(sample_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for idx, (text, annotations) in enumerate(data[:num_examples]):
        print(f"\n--- Example {idx + 1} ---")
        ents = annotations.get("entities", [])
        
        # Display text snippet containing annotations to save space
        if ents:
            first_ent_start = min(e[0] for e in ents)
            last_ent_end = max(e[1] for e in ents)
            start_context = max(0, first_ent_start - 100)
            end_context = min(len(text), last_ent_end + 100)
            snippet = text[start_context:end_context].strip()
            print(f"Text Snippet (around entities):\n... {repr(snippet)} ...")
        else:
            print(f"Text (no entities found):\n{repr(text[:300])}...")
            
        print("Annotations:")
        for start, end, label in ents:
            ent_text = text[start:end].replace('\n', ' ').strip()
            print(f"  [{label}] ({start}-{end}): {repr(ent_text)}")

def main():
    processed_dir = BASE_DIR / "processed"
    reports_dir = BASE_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    master_path = processed_dir / "spacy_training_data_v7.json"
    sample_path = processed_dir / "spacy_training_data_v7_sample.json"
    report_path = reports_dir / "sector_v7_report.txt"

    stats = validate_and_analyze(master_path)
    if not stats:
        sys.exit(1)

    # Validate overlaps
    has_validation_failures = False
    print("\n--- Validation Results ---")
    if stats["overlaps"]:
        print(f"WARNING: Found {len(stats['overlaps'])} overlapping spans!")
        for overlap in stats["overlaps"][:10]:
            print(f"  Example {overlap['example_index']}:")
            print(f"    Ent 1: {overlap['ent1']}")
            print(f"    Ent 2: {overlap['ent2']}")
        has_validation_failures = True
    else:
        print("PASS: No overlapping spans found. All SECTOR annotations are disjoint from COMPANY and PERCENTAGE spans.")

    # Write report
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("V7 Dataset Inspection & Sector Distribution Report\n")
        f.write("="*60 + "\n\n")
        
        f.write(f"Total Examples in Master Dataset: {stats['total_examples']}\n\n")
        
        f.write("Entity Label Distribution:\n")
        f.write("-"*30 + "\n")
        for label, count in stats["label_counts"].most_common():
            f.write(f"  {label:<15}: {count:5d}\n")
        f.write("\n")
        
        f.write("Validation Status:\n")
        f.write("-"*30 + "\n")
        if stats["overlaps"]:
            f.write(f"  FAILED: Found {len(stats['overlaps'])} overlapping entity spans.\n")
        else:
            f.write("  PASSED: No overlapping entity spans detected.\n")
        f.write("\n")
        
        f.write("Top 50 Extracted Sectors and Frequency Counts:\n")
        f.write("-"*60 + "\n")
        f.write(f"  {'Rank':<5} | {'Sector Name':<35} | {'Frequency':<10}\n")
        f.write(f"  {'-'*4} | {'-'*35} | {'-'*10}\n")
        
        for idx, (sector, count) in enumerate(stats["sector_counts"].most_common(50)):
            f.write(f"  {idx + 1:<5d} | {sector:<35} | {count:<10d}\n")
            
    print(f"\nSaved distribution and inspection report to {report_path.name}")

    # Print top 10 sectors to console
    print("\nTop 10 Sectors by Frequency:")
    for idx, (sector, count) in enumerate(stats["sector_counts"].most_common(10)):
        print(f"  {idx + 1}. {sector}: {count}")

    # Print sample examples
    print_sample_examples(sample_path, num_examples=5)

    if has_validation_failures:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()
