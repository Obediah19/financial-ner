import argparse
import glob
import re
import sys
from pathlib import Path
import fitz
import spacy

def run_benchmark(model_path, pdf_dir, output_report_path="../reports/real_world_benchmark.txt"):
    print(f"Loading spaCy model from {model_path}...")
    try:
        nlp = spacy.load(model_path)
    except Exception as e:
        print(f"Error loading model: {e}")
        return

    pdf_files = sorted(glob.glob(str(Path(pdf_dir) / "*.pdf")))
    if not pdf_files:
        print(f"No PDF files found in {pdf_dir}")
        return

    print(f"Found {len(pdf_files)} PDFs for real-world benchmarking.")
    output_report_path = Path(output_report_path)
    output_report_path.parent.mkdir(parents=True, exist_ok=True)

    bad_fragments = {
        "ltd", "limited", "company ltd", "company limited", "finance", "banks",
        "power", "products", "services", "trust", "fund", "category", "scheme"
    }

    bad_headings = {
        "PORTFOLIO", "TOP TEN HOLDINGS", "BENCHMARK", "RISKOMETER", 
        "CATEGORY", "SCHEME", "EQUITY", "DEBT HOLDINGS", "TREPS", 
        "GRAND TOTAL", "TOTAL"
    }

    results = []

    for pdf_path in pdf_files:
        pdf_name = Path(pdf_path).name
        print(f"Processing {pdf_name}...")
        
        try:
            doc = fitz.open(pdf_path)
        except Exception as e:
            print(f"Error opening {pdf_name}: {e}")
            continue

        company_count = 0
        percentage_count = 0
        all_companies = []
        all_percentages = []
        fragment_count = 0
        suspicious_count = 0

        # We will process a subset of pages or all pages. Let's process up to 30 pages to prevent long runs.
        pages_to_process = min(len(doc), 30)

        for page_num in range(pages_to_process):
            text = doc.load_page(page_num).get_text("text")
            if not text.strip():
                continue

            spacy_doc = nlp(text)
            for ent in spacy_doc.ents:
                ent_text = ent.text.strip()
                if ent.label_ == "COMPANY":
                    company_count += 1
                    all_companies.append(ent_text)
                    
                    # Fragment check
                    ent_lower = ent_text.rstrip(".").strip().lower()
                    if ent_lower in bad_fragments or len(ent_text) < 5:
                        fragment_count += 1
                    
                    # Suspicious check (heading or too long/short)
                    ent_upper = ent_text.upper()
                    if any(bh in ent_upper for bh in bad_headings) or len(ent_text) > 100:
                        suspicious_count += 1

                elif ent.label_ == "PERCENTAGE":
                    percentage_count += 1
                    all_percentages.append(ent_text)

        # Compute rates
        total_entities = company_count + percentage_count
        
        # Duplicate rates
        unique_companies = set(all_companies)
        unique_percentages = set(all_percentages)
        
        comp_dup_rate = 1.0 - (len(unique_companies) / len(all_companies)) if all_companies else 0.0
        pct_dup_rate = 1.0 - (len(unique_percentages) / len(all_percentages)) if all_percentages else 0.0
        
        fragment_rate = fragment_count / company_count if company_count else 0.0
        
        results.append({
            "pdf_name": pdf_name,
            "company_count": company_count,
            "percentage_count": percentage_count,
            "total_entities": total_entities,
            "comp_dup_rate": f"{comp_dup_rate:.2%}",
            "pct_dup_rate": f"{pct_dup_rate:.2%}",
            "fragment_rate": f"{fragment_rate:.2%}",
            "suspicious_count": suspicious_count
        })

    # Output reports/real_world_benchmark.txt
    with open(output_report_path, "w", encoding="utf-8") as rf:
        rf.write("Real-World Model Inference Benchmark\n")
        rf.write("="*80 + "\n")
        for res in results:
            rf.write(f"PDF Name: {res['pdf_name']}\n")
            rf.write(f"  COMPANY entities extracted   : {res['company_count']}\n")
            rf.write(f"  PERCENTAGE entities extracted : {res['percentage_count']}\n")
            rf.write(f"  COMPANY Duplicate Rate        : {res['comp_dup_rate']}\n")
            rf.write(f"  PERCENTAGE Duplicate Rate      : {res['pct_dup_rate']}\n")
            rf.write(f"  COMPANY Fragment/Short Rate   : {res['fragment_rate']}\n")
            rf.write(f"  Suspicious Heading/Long Count : {res['suspicious_count']}\n")
            rf.write("-"*80 + "\n")
            
    print(f"Benchmark report prepared and saved to {output_report_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Path to trained spaCy model-best or model-last")
    parser.add_argument("--pdf_dir", required=True, help="Directory containing unseen PDFs (e.g. ../raw/factsheets/hdfc)")
    parser.add_argument("--output", default="../reports/real_world_benchmark.txt", help="Output report file path")
    args = parser.parse_args()

    # DO NOT EXECUTE automatically as per rules.
    # To run manually: py evaluate_real_world.py --model ../training_v6/model-best --pdf_dir ../raw/factsheets/hdfc
    run_benchmark(args.model, args.pdf_dir, args.output)
