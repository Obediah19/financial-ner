import sys
import json
import re
from pathlib import Path

# Expanded list of AMFI sectors + Debt ratings
KNOWN_SECTORS = {
    "Banks", "Finance", "Insurance", "IT - Software", "Automobiles",
    "Power", "Retailing", "Telecom - Services", "Cement & Cement Products",
    "Petroleum Products", "Pharmaceuticals & Biotechnology",
    "Auto Components", "Construction", "Consumer Durables", "Chemicals & Petrochemicals",
    "Aerospace & Defense", "Leisure Services", "Industrial Products",
    "Diversified Fmcg", "Gas", "Healthcare Services", "Agricultural, Commercial & Construction Vehicles",
    "Textiles & Apparels", "Entertainment", "Realty", "Metals & Minerals Trading",
    "Non - Ferrous Metals", "Industrial Manufacturing", "Commercial Services & Supplies",
    "Transport Services", "Beverages", "Capital Markets", "Food Products",
    "Household Products", "Personal Products", "Cigarettes & Tobacco Products",
    "Oil", "Agricultural Food & Other Products", "Financial Technology (Fintech)",
    "IT - Services", "Fertilizers & Agrochemicals", "Ferrous Metals", 
    "Consumable Fuels", "Diversified", "Sovereign", "REIT",
    
    # Common debt ratings
    "ICRA - A1+", "CARE - A1+", "IND - A1+", "CRISIL A1+", "CRISIL - A1+",
    "CARE - A1+ / IND - A1+", "AAA", "AA+", "AA", "AA-", "A1+", 
    "CRISIL AAA", "CRISIL AA+", "CRISIL AA-", "CRISIL A+"
}

def is_percentage(line):
    try:
        float(line.replace("%", "").strip())
        return True
    except:
        return False

def is_sector(candidate_str):
    # Normalize string for checking
    c = candidate_str.strip()
    if c in KNOWN_SECTORS:
        return True
    
    # Fuzzy match for ratings like "CRISIL - A1+"
    for rating in ["A1+", "AAA", "AA+", "AA-"]:
        if rating in c:
            return True
            
    return False

def parse_fund_portfolio(lines):
    holdings = []
    accumulator = []
    
    for line in lines:
        line_clean = line.strip()
        
        # Skip empty lines or known headers
        if not line_clean:
            continue
        if line_clean in ["PORTFOLIO", "EQUITY & EQUITY RELATED", "DEBT & DEBT RELATED", 
                          "UNITS ISSUED BY REIT & INVIT", "Units issued by ReIT",
                          "Government Securities (Central/State)", "Sub Total", "Total"]:
            continue
        if "Company/Instrument" in line_clean or "Industry+" in line_clean or line_clean == "NAV" or line_clean == "% to":
            continue
            
        if is_percentage(line_clean):
            # Ignore secondary percentages (like Derivative exposure)
            if not accumulator:
                continue
                
            pct_val = float(line_clean.replace("%", "").strip())
            
            # Find the longest suffix of the accumulator that matches a KNOWN_SECTOR
            matched_len = 0
            for length in range(len(accumulator), 0, -1):
                candidate = " ".join(accumulator[-length:])
                if is_sector(candidate):
                    matched_len = length
                    break
            
            if matched_len > 0:
                sector_str = " ".join(accumulator[-matched_len:])
                company_str = " ".join(accumulator[:-matched_len])
            else:
                # Fallback: Assume the last line is the sector
                if len(accumulator) > 1:
                    sector_str = accumulator[-1]
                    company_str = " ".join(accumulator[:-1])
                else:
                    sector_str = "Unknown"
                    company_str = accumulator[0]
            
            # Clean up company string (remove bullets like •)
            company_str = re.sub(r"^[•\-\s]+", "", company_str).strip()
            
            # Save holding
            if company_str:
                holdings.append({
                    "company": company_str,
                    "sector": sector_str,
                    "percentage": pct_val
                })
            
            # Reset for next holding
            accumulator = []
            
        else:
            # Not a percentage, so it's part of Company or Sector
            accumulator.append(line_clean)
            
    return holdings

def main():
    input_path = Path("../raw/factsheets/hdfc/HDFC_001.portfolio.cleaned.txt")
    
    if not input_path.exists():
        print(f"File not found: {input_path}")
        return

    with open(input_path, "r", encoding="utf-8") as f:
        text = f.read()

    # Isolate HDFC Flexi Cap Fund
    # It starts around "HDFC Flexi Cap Fund" and ends at the next "--- PAGE"
    fund_start = text.find("HDFC Flexi Cap Fund")
    if fund_start == -1:
        print("Could not find HDFC Flexi Cap Fund in the file.")
        return
        
    fund_end = text.find("--- PAGE", fund_start)
    if fund_end == -1:
        fund_end = len(text)
        
    fund_text = text[fund_start:fund_end]
    
    lines = fund_text.splitlines()
    
    holdings = parse_fund_portfolio(lines)
    
    # Print the first 50 rows
    print("[\n" + ",\n".join(
        f'    ("{h["company"]}", "{h["sector"]}", {h["percentage"]})' for h in holdings[:50]
    ) + "\n]")
    
    print(f"\nTotal holdings extracted for HDFC Flexi Cap Fund: {len(holdings)}")

if __name__ == "__main__":
    main()
