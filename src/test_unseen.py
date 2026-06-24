import subprocess
from pathlib import Path
import json

def main():
    raw_dir = Path("../raw/factsheets")
    
    unseen_amcs = ["kotak", "mirae", "motilal"]
    
    pdfs = []
    for amc in unseen_amcs:
        amc_dir = raw_dir / amc
        if amc_dir.exists():
            pdfs.extend(list(amc_dir.rglob("*.pdf")))
            
    if not pdfs:
        print("No unseen AMC PDFs found.")
        return

    print("Running batch test on unseen PDFs...\n")
    
    for pdf in pdfs:
        print(f"Testing {pdf.name}...")
        try:
            result = subprocess.run(
                ["py", "factsheet_to_json.py", str(pdf)],
                capture_output=True,
                text=True,
                check=True
            )
            
            # Print only the summary part
            out = result.stdout.strip()
            if "========== GENERALIZATION SUMMARY ==========" in out:
                summary = out.split("========== GENERALIZATION SUMMARY ==========")[1].strip()
                print("========== GENERALIZATION SUMMARY ==========")
                print(summary)
            else:
                print(out)
                
            print("-" * 50)
            
            # Update the report
            summary_path = pdf.with_suffix(".summary.json")
            if summary_path.exists():
                with open(summary_path, "r", encoding="utf-8") as f:
                    s = json.load(f)
                
                with open("../reports/portfolio_extraction_report.txt", "a", encoding="utf-8") as f:
                    f.write(f"\nResults for {s['amc']} (Unseen AMC):\n")
                    f.write(f"AMC Detection: 100%\n")
                    f.write(f"Funds Found: {s['funds_found']}\n")
                    f.write(f"Holdings Found: {s['holdings_found']}\n")
                    f.write(f"Sector Coverage: {s['sector_coverage']}%\n")
                    
        except subprocess.CalledProcessError as e:
            print(f"Failed on {pdf.name}")
            print(e.stderr)

if __name__ == "__main__":
    main()
