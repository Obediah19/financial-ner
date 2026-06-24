import sys
import json
import re
from pathlib import Path

def extract_holdings_from_text(input_path, output_path):
    with open(input_path, "r", encoding="utf-8") as f:
        # Read lines, removing surrounding whitespace and ignoring empty lines
        lines = [line.strip() for line in f if line.strip()]

    holdings = []
    current_block = []
    
    # Regex to detect a percentage value, e.g., "8.79" or "8.79%"
    pct_pattern = re.compile(r"^(\d+\.\d{2})\%?$")

    for line in lines:
        # Ignore common headers and footers that aren't part of a holding
        if line.startswith("--- PAGE"):
            continue
        if line in ["PORTFOLIO", "EQUITY & EQUITY RELATED", "DEBT & DEBT RELATED", "Sub Total"]:
            continue
        if "Company/Instrument" in line or "Industry+" in line or line == "NAV" or line == "% to":
            continue
            
        current_block.append(line)
        
        match = pct_pattern.match(line)
        if match:
            # We hit a percentage, so the block is complete
            percentage = float(match.group(1))
            
            # A valid holding block should have at least Company, Sector, and Percentage
            if len(current_block) >= 3:
                # The first line is usually the company name
                company = current_block[0]
                # Remove common PDF bullet points or leading markers
                company = re.sub(r"^[•\-\s]+", "", company)
                
                # The lines in between are the sector
                sector = " ".join(current_block[1:-1])
                
                holdings.append({
                    "company": company,
                    "sector": sector,
                    "percentage": percentage
                })
            elif len(current_block) == 2:
                # Fallback if Company and Sector somehow ended up on the same line
                holdings.append({
                    "company": current_block[0],
                    "sector": "Unknown",
                    "percentage": percentage
                })
                
            # Reset block for the next holding
            current_block = []

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(holdings, f, indent=2, ensure_ascii=False)

def main():
    if len(sys.argv) < 2:
        print("Usage: py extract_holdings.py <input_file.txt>")
        return

    input_path = Path(sys.argv[1])
    if not input_path.exists():
        print(f"File not found: {input_path}")
        return

    output_path = input_path.with_suffix(".json")
    
    print(f"Extracting holdings from {input_path} ...")
    extract_holdings_from_text(input_path, output_path)
    print(f"Saved extracted holdings to: {output_path}")

if __name__ == "__main__":
    main()
