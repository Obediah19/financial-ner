import json
import sys
import argparse
from collections import Counter
from pathlib import Path

def validate(dataset_path, pdf_name, report_dir="reports"):
    dataset_path = Path(dataset_path)
    if not dataset_path.exists():
        print(f"Error: Dataset path {dataset_path} does not exist.")
        return False

    with open(dataset_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    total_examples = len(data)
    zero_entity_examples = 0
    company_entities = []
    percentage_entities = []
    failures = []

    # Case-insensitive fragment checklist
    bad_fragments = {
        "ltd", "limited", "company ltd", "company limited", "finance", "banks",
        "power", "products", "services", "trust", "fund", "category", "scheme"
    }

    # Headings check helper
    def is_obvious_heading(entity):
        entity_clean = entity.strip().upper()
        bad_headings = {
            "PORTFOLIO", "TOP TEN HOLDINGS", "BENCHMARK", "RISKOMETER", 
            "CATEGORY", "SCHEME", "EQUITY", "DEBT HOLDINGS", "TREPS", 
            "GRAND TOTAL", "TOTAL"
        }
        # Reject if the entity is exactly one of these headings or contains them
        for bh in bad_headings:
            if bh == entity_clean or entity_clean.startswith(bh) or entity_clean.endswith(bh):
                return True
        return False

    short_companies = 0
    total_companies = 0

    for text, annotations in data:
        ents = annotations.get("entities", [])
        if len(ents) == 0:
            zero_entity_examples += 1
        
        for start, end, label in ents:
            entity_text = text[start:end].strip()
            if label == "COMPANY":
                total_companies += 1
                company_entities.append(entity_text)
                if len(entity_text) < 5:
                    short_companies += 1
                
                # Check for fragments (case-insensitive, strip dots/spaces)
                entity_lower = entity_text.rstrip(".").strip().lower()
                if entity_lower in bad_fragments:
                    failures.append(f"COMPANY entity matches bad fragment: {repr(entity_text)}")
                
                # Check for headings
                if is_obvious_heading(entity_text):
                    failures.append(f"COMPANY entity matches obvious heading: {repr(entity_text)}")

            elif label == "PERCENTAGE":
                percentage_entities.append(entity_text)

    # 1. Total examples < 20
    if total_examples < 20:
        failures.append(f"Total examples ({total_examples}) is less than 20.")

    # 2. More than 5% of COMPANY entities are shorter than 5 characters
    if total_companies > 0:
        short_ratio = short_companies / total_companies
        if short_ratio > 0.05:
            failures.append(f"More than 5% of COMPANY entities are shorter than 5 characters ({short_companies}/{total_companies} = {short_ratio:.2%}).")
    else:
        failures.append("No COMPANY entities found.")

    # 3. More than 10% of examples contain zero entities
    if total_examples > 0:
        zero_ratio = zero_entity_examples / total_examples
        if zero_ratio > 0.10:
            failures.append(f"More than 10% of examples contain zero entities ({zero_entity_examples}/{total_examples} = {zero_ratio:.2%}).")
    else:
        failures.append("Dataset is empty.")

    # 4. No PERCENTAGE entities found
    if len(percentage_entities) == 0:
        failures.append("No PERCENTAGE entities found.")

    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)

    if failures:
        # Save failure report
        failure_report_path = report_dir / f"{pdf_name}_failure_report.txt"
        with open(failure_report_path, "w", encoding="utf-8") as rf:
            rf.write(f"Validation Failure Report for {pdf_name}\n")
            rf.write("="*80 + "\n")
            rf.write(f"Total Examples: {total_examples}\n")
            rf.write(f"Total COMPANY Entities: {total_companies}\n")
            rf.write(f"Total PERCENTAGE Entities: {len(percentage_entities)}\n\n")
            rf.write("Failures encountered:\n")
            for fail in set(failures):
                rf.write(f"- {fail}\n")
        print(f"Validation failed for {pdf_name}. Saved failure report to {failure_report_path}")
        return False
    else:
        # Save inspection report
        inspection_report_path = report_dir / f"{pdf_name}_inspection_report.txt"
        
        company_counts = Counter(company_entities)
        pct_counts = Counter(percentage_entities)
        once_companies = [c for c, count in company_counts.items() if count == 1]
        
        with open(inspection_report_path, "w", encoding="utf-8") as rf:
            rf.write(f"Inspection Report for {pdf_name}\n")
            rf.write("="*80 + "\n")
            rf.write(f"Total Examples: {total_examples}\n")
            rf.write(f"Total COMPANY Entities: {len(company_entities)}\n")
            rf.write(f"Total PERCENTAGE Entities: {len(percentage_entities)}\n\n")
            
            rf.write("Top COMPANY Entities:\n")
            for c, count in company_counts.most_common(50):
                rf.write(f"  {count:4d} x {c}\n")
            rf.write("\n" + "="*40 + "\n\n")
            
            rf.write("Top PERCENTAGE Entities:\n")
            for p, count in pct_counts.most_common(50):
                rf.write(f"  {count:4d} x {p}\n")
            rf.write("\n" + "="*40 + "\n\n")
            
            rf.write(f"COMPANY Entities Occurring Only Once ({len(once_companies)} total):\n")
            for c in sorted(once_companies):
                rf.write(f"  {c}\n")
        
        print(f"Validation passed for {pdf_name}. Saved inspection report to {inspection_report_path}")
        return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--report_dir", default="../reports")
    args = parser.parse_args()

    success = validate(args.dataset, args.pdf, args.report_dir)
    sys.exit(0 if success else 1)
