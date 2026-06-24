import json
import sys
from collections import Counter
from pathlib import Path

# Reconfigure stdout to prevent encoding errors on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent.parent

def analyze_dataset(master_path):
    print(f"\nAnalyzing dataset: {master_path.name}...")
    if not master_path.exists():
        print(f"Error: {master_path.name} does not exist.")
        return None

    with open(master_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    total_examples = len(data)
    label_counts = Counter()
    amc_counts = Counter()
    fund_counts = Counter()
    overlaps = []

    for idx, (text, annotations) in enumerate(data):
        ents = annotations.get("entities", [])
        
        # Check overlaps
        for i in range(len(ents)):
            s1, e1, l1 = ents[i]
            label_counts[l1] += 1
            ent_text = text[s1:e1].strip()
            
            if l1 == "AMC":
                amc_counts[ent_text] += 1
            elif l1 == "FUND":
                fund_counts[ent_text] += 1
                
            for j in range(i + 1, len(ents)):
                s2, e2, l2 = ents[j]
                if max(s1, s2) < min(e1, e2):
                    overlaps.append({
                        "example_index": idx,
                        "ent1": (s1, e1, l1, text[s1:e1]),
                        "ent2": (s2, e2, l2, text[s2:e2])
                    })

    return {
        "total_examples": total_examples,
        "label_counts": label_counts,
        "amc_counts": amc_counts,
        "fund_counts": fund_counts,
        "overlaps": overlaps,
        "raw_data": data
    }

def main():
    processed_dir = BASE_DIR / "processed"
    reports_dir = BASE_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    
    master_path = processed_dir / "spacy_training_data_v8a.json"
    report_path = reports_dir / "fund_amc_v8a_report.txt"
    
    stats = analyze_dataset(master_path)
    if not stats:
        sys.exit(1)
        
    validation_passed = len(stats["overlaps"]) == 0
    print("\n--- Validation Results ---")
    if not validation_passed:
        print(f"WARNING: Found {len(stats['overlaps'])} overlapping spans!")
        for overlap in stats["overlaps"][:10]:
            print(f"  Example {overlap['example_index']}:")
            print(f"    Ent 1: {overlap['ent1']}")
            print(f"    Ent 2: {overlap['ent2']}")
    else:
        print("PASS: No overlapping spans found. AMC, FUND, COMPANY, SECTOR, and PERCENTAGE spans are all completely disjoint.")
        
    # Write report
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("V8A Dataset Inspection & AMC/FUND Distribution Report\n")
        f.write("="*60 + "\n\n")
        
        f.write(f"Total Examples in V8A Master Dataset: {stats['total_examples']}\n\n")
        
        f.write("Entity Label Distribution:\n")
        f.write("-"*30 + "\n")
        for label, count in stats["label_counts"].most_common():
            f.write(f"  {label:<15}: {count:5d}\n")
        f.write("\n")
        
        f.write("Validation Status:\n")
        f.write("-"*30 + "\n")
        if validation_passed:
            f.write("  PASSED: No overlapping entity spans detected.\n")
        else:
            f.write(f"  FAILED: Found {len(stats['overlaps'])} overlapping entity spans.\n")
        f.write("\n")
        
        f.write("AMC Entity Frequencies:\n")
        f.write("-"*40 + "\n")
        for amc, count in stats["amc_counts"].most_common():
            f.write(f"  {amc:<25}: {count:5d}\n")
        f.write("\n")
        
        f.write("Top 50 FUND Entity Frequencies:\n")
        f.write("-"*60 + "\n")
        f.write(f"  {'Rank':<5} | {'Fund Name':<35} | {'Frequency':<10}\n")
        f.write(f"  {'-'*4} | {'-'*35} | {'-'*10}\n")
        for idx, (fund, count) in enumerate(stats["fund_counts"].most_common(50)):
            f.write(f"  {idx + 1:<5d} | {fund:<35} | {count:<10d}\n")
        f.write("\n")
        
        # Include 5 sample annotations in report
        f.write("Sample Annotations (5 Examples):\n")
        f.write("="*60 + "\n")
        for idx, (text, annotations) in enumerate(stats["raw_data"][:5]):
            f.write(f"\n--- Example {idx + 1} ---\n")
            ents = annotations.get("entities", [])
            if ents:
                first_ent_start = min(e[0] for e in ents)
                last_ent_end = max(e[1] for e in ents)
                start_context = max(0, first_ent_start - 50)
                end_context = min(len(text), last_ent_end + 50)
                f.write(f"Text snippet: ... {repr(text[start_context:end_context].strip())} ...\n")
            else:
                f.write(f"Text snippet: {repr(text[:200])}...\n")
            f.write("Entities:\n")
            for start, end, label in ents:
                ent_text = text[start:end].replace('\n', ' ').strip()
                f.write(f"  [{label}] ({start}-{end}): {repr(ent_text)}\n")
            f.write("-"*60 + "\n")
            
    print(f"Saved distribution and inspection report to {report_path.name}")
    
    # Print summary to console
    print("\nAMC Frequencies:")
    for amc, count in stats["amc_counts"].most_common():
        print(f"  {amc}: {count}")
        
    print("\nTop 10 FUND Frequencies:")
    for idx, (fund, count) in enumerate(stats["fund_counts"].most_common(10)):
        print(f"  {idx + 1}. {fund}: {count}")
        
    # Print samples to console
    print("\nFormated 5 sample annotations printed in report.")
    
    if not validation_passed:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()
