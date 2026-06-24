import sys
import json
import re
import fitz
from pathlib import Path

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

KNOWN_SECTORS_LOWER = {s.lower(): s for s in KNOWN_SECTORS}

SECTOR_ALIASES = {
    "financials": "Finance",
    "financial services": "Finance",
    "software": "IT - Software",
    "information technology": "IT - Software",
    "pharma": "Pharmaceuticals & Biotechnology",
    "telecom": "Telecom - Services",
    "telecommunication": "Telecom - Services",
    "fmcg": "Diversified Fmcg",
    "consumer non durables": "Consumer Durables",
    "healthcare": "Healthcare Services",
    "auto": "Automobiles",
    "cement": "Cement & Cement Products",
    "media & entertainment": "Entertainment",
    "oil & gas": "Oil"
}

def is_percentage(line):
    try:
        float(line.replace("%", "").strip())
        return True
    except:
        return False

def is_sector(candidate_str):
    c = candidate_str.strip().lower()
    
    if c in SECTOR_ALIASES:
        c = SECTOR_ALIASES[c].lower()
        
    if c in KNOWN_SECTORS_LOWER:
        return KNOWN_SECTORS_LOWER[c]
    
    c_upper = candidate_str.strip().upper()
    for rating in ["A1+", "AAA", "AA+", "AA-"]:
        if rating in c_upper:
            return candidate_str.strip()
            
    return None

def clean_portfolio_text(text):
    out_lines = []
    skip_footer = False
    skip_stats_block = False

    remove_keywords = [
        "PERFORMANCE", "STATISTICAL MEASURES", "AUM",
        "ASSETS UNDER MANAGEMENT", "EXIT LOAD", "BENCHMARK",
        "FUND MANAGER", "DATE OF ALLOTMENT", "INCEPTION DATE"
    ]

    for line in text.splitlines():
        line_clean = line.strip()
        upper_line = line_clean.upper()

        if "--- PAGE" in upper_line:
            skip_footer = False
            skip_stats_block = False
            out_lines.append(line)
            continue

        if "GRAND TOTAL" in upper_line or "100.00%" in upper_line or upper_line == "100.00":
            skip_footer = True
            continue

        if skip_footer:
            continue

        if upper_line == "PORTFOLIO" or "PORTFOLIO AS ON" in upper_line or "COMPANY/ISSUER" in upper_line or "COMPANY / ISSUER" in upper_line or "INSTRUMENT" in upper_line:
            skip_stats_block = False
            out_lines.append(line)
            continue

        if any(kw in upper_line for kw in remove_keywords):
            skip_stats_block = True
            continue

        if skip_stats_block:
            continue

        if line_clean:
            out_lines.append(line)

    return out_lines

def parse_fund_portfolio(cleaned_lines):
    holdings = []
    accumulator = []
    current_sector_header = "Unknown"
    
    for line in cleaned_lines:
        line_clean = line.strip()
        
        if not line_clean:
            continue
            
        # Fix 1: Header accumulation
        if line_clean == "PORTFOLIO" or "portfolio as on" in line_clean.lower() or ("--- PAGE" in line_clean and "PORTFOLIO ---" in line_clean):
            accumulator = []
            current_sector_header = "Unknown"
            continue
            
        if line_clean in ["EQUITY & EQUITY RELATED", "DEBT & DEBT RELATED", 
                          "UNITS ISSUED BY REIT & INVIT", "Units issued by ReIT",
                          "Government Securities (Central/State)", "Sub Total", "Total"]:
            continue
            
        # Common stray headers
        if ("Company/Instrument" in line_clean or "Industry+" in line_clean or 
            line_clean == "NAV" or line_clean == "% to" or 
            line_clean == "exposure" or line_clean == "of" or line_clean == "Derivative" or 
            line_clean == "AMFI Classification" or "Name of Instrument" in line_clean or 
            "% to Net Assets" in line_clean or "MONEY MARKET INSTRUMENTS" in line_clean.upper() or
            line_clean == "Instrument" or line_clean == "Rating" or line_clean == "Industry"):
            continue
            
        # Fix 2: Company + Sector on same line
        if not is_percentage(line_clean):
            matched_sector_in_line = False
            for sector_lower, sector_proper in KNOWN_SECTORS_LOWER.items():
                if line_clean.lower().endswith(sector_lower) and len(line_clean) > len(sector_lower) + 1:
                    company_part = line_clean[:-len(sector_lower)].strip()
                    accumulator.append(company_part)
                    accumulator.append(sector_proper)
                    matched_sector_in_line = True
                    break
            
            if matched_sector_in_line:
                continue
            else:
                accumulator.append(line_clean)
            continue
            
        # We hit a percentage
        if not accumulator:
            # Ignore second percentages
            continue
            
        pct_val = float(line_clean.replace("%", "").strip())
        
        matched_len = 0
        sector_str = None
        
        # Suffix matching
        for length in range(len(accumulator), 0, -1):
            candidate = " ".join(accumulator[-length:])
            matched_sec = is_sector(candidate)
            if matched_sec:
                matched_len = length
                sector_str = matched_sec
                break
                
        # Fix 3: Mashed sector wraps
        if matched_len == 0 and len(accumulator) >= 2:
            candidate_mashed = accumulator[-2] + " " + accumulator[-1]
            for sector_lower, sector_proper in KNOWN_SECTORS_LOWER.items():
                if candidate_mashed.lower().endswith(sector_lower):
                    sector_str = sector_proper
                    mashed_company = candidate_mashed[:-len(sector_lower)].strip()
                    company_str = " ".join(accumulator[:-2] + [mashed_company])
                    matched_len = -1 # Flag to avoid triggering the next block
                    current_sector_header = sector_str
                    break
                    
        if matched_len > 0:
            company_str = " ".join(accumulator[:-matched_len])
            current_sector_header = sector_str
        elif matched_len == 0:
            # Prefix matching (Sector header before company)
            first_sec = None
            prefix_len = 0
            for length in range(len(accumulator)-1, 0, -1):
                candidate = " ".join(accumulator[:length])
                matched = is_sector(candidate)
                if matched:
                    first_sec = matched
                    prefix_len = length
                    break
                    
            if first_sec:
                sector_str = first_sec
                company_str = " ".join(accumulator[prefix_len:])
                current_sector_header = sector_str
            else:
                # Inherit sector from previous row
                sector_str = current_sector_header
                company_str = " ".join(accumulator)
                
        company_str = re.sub(r"^[•\-\s]+", "", company_str).strip()
        
        if company_str:
            holdings.append({
                "company": company_str,
                "sector": sector_str,
                "percentage": pct_val
            })
            
        accumulator = []
        
    return holdings

def is_portfolio_page(text):
    text_lower = text.lower()
    keywords = [
        "% of nav", "% to nav", "% of net assets", "portfolio as on",
        "instrument", "rating / industry"
    ]
    for kw in keywords:
        if kw in text_lower:
            return True
    return False

def process_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    all_holdings = []
    
    for page_num, page in enumerate(doc, start=1):
        text = page.get_text("text")
        
        if is_portfolio_page(text):
            page_content = f"--- PAGE {page_num} PORTFOLIO ---\n{text}"
            cleaned_lines = clean_portfolio_text(page_content)
            page_holdings = parse_fund_portfolio(cleaned_lines)
            all_holdings.extend(page_holdings)
            
    return all_holdings

def main():
    if len(sys.argv) < 2:
        print("Usage: py predict_portfolio.py <pdf_path>")
        return

    pdf_path = Path(sys.argv[1])
    if not pdf_path.exists():
        print(f"File not found: {pdf_path}")
        return

    #print(f"Processing PDF: {pdf_path}")
    holdings = process_pdf(pdf_path)
    
    holdings_found = len(holdings)
    holdings_with_sector = sum(1 for h in holdings if h["sector"] != "Unknown")
    
    print(f"{pdf_path.name}: {holdings_found} holdings found | {holdings_with_sector} with sector | {holdings_found} with percentage")
    
    output_path = pdf_path.with_suffix(".portfolio.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(holdings, f, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    main()
