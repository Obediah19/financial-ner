import sys
import json
import re
import fitz
from pathlib import Path

# Import portfolio parsing functions
from predict_portfolio import is_portfolio_page, clean_portfolio_text, parse_fund_portfolio

AMC_MAP = {
    "axis": "Axis",
    "hdfc": "HDFC",
    "icici": "ICICI Prudential",
    "sbi": "SBI",
    "nippon": "Nippon India",
    "dsp": "DSP",
    "kotak": "Kotak",
    "quant": "Quant",
    "mirae": "Mirae Asset",
    "motilal": "Motilal Oswal",
    "edelweiss": "Edelweiss",
    "tata": "Tata",
    "uti": "UTI"
}

def extract_amc_heuristic(pdf_path):
    prefix = pdf_path.stem.split('_')[0].lower()
    return AMC_MAP.get(prefix, prefix.title())

def extract_fund_heuristic(text):
    # Regex to find something ending in Fund, Scheme, ETF, FOF, Plan
    fund_pattern = re.compile(r"(?i)\b([A-Za-z&().,\-\s]+(?:Fund|Scheme|ETF|FOF|Plan))\b")
    
    for line in text.splitlines()[:30]:
        line_clean = line.strip()
        # Avoid full sentences or objective descriptions
        if len(line_clean) > 80 or "investing" in line_clean.lower() or "objective" in line_clean.lower():
            continue
            
        match = fund_pattern.search(line_clean)
        if match:
            # Clean up match
            fund = match.group(1).strip()
            # Remove leading non-word characters and common prefixes
            fund = re.sub(r"^.*?---\s*", "", fund)
            fund = re.sub(r"^[^\w]+", "", fund)
            if fund:
                return fund
                
    return "Unknown Fund"

def process_factsheet(pdf_path):
    doc = fitz.open(pdf_path)
    
    amc_name = extract_amc_heuristic(pdf_path)
    results = []
    
    for page_num, page in enumerate(doc, start=1):
        text = page.get_text("text")
        
        if is_portfolio_page(text):
            # Find fund name on this page via regex header search
            fund_name = extract_fund_heuristic(text)
            
            page_content = f"--- PAGE {page_num} PORTFOLIO ---\n{text}"
            cleaned_lines = clean_portfolio_text(page_content)
            holdings = parse_fund_portfolio(cleaned_lines)
            
            if holdings:
                results.append({
                    "amc": amc_name,
                    "fund": fund_name,
                    "holdings": holdings
                })
                
    return results

def main():
    if len(sys.argv) != 2:
        print("Usage: py factsheet_to_json.py <pdf_path>")
        return

    pdf_path = Path(sys.argv[1])
    if not pdf_path.exists():
        print(f"File not found: {pdf_path}")
        return

    print(f"Processing {pdf_path.name}...")
    results = process_factsheet(pdf_path)
    
    output_path = pdf_path.with_suffix(".structured.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
        
    print(f"Extraction complete! Saved to {output_path}")
    
    # Print summary
    total_holdings = sum(len(f["holdings"]) for f in results)
    total_with_sector = sum(1 for f in results for h in f["holdings"] if h["sector"] != "Unknown")
    
    print("\n========== GENERALIZATION SUMMARY ==========")
    print(f"AMC Found: {results[0]['amc'] if results else 'Unknown'}")
    
    # Deduplicate funds for counting
    unique_funds = {f["fund"] for f in results if f["fund"] != "Unknown Fund"}
    
    sector_coverage = round((total_with_sector / total_holdings * 100), 2) if total_holdings else 0.0
    unknown_sector_rows = total_holdings - total_with_sector
    amc_detected = results[0]['amc'] if results else 'Unknown'
    
    print("\n========== GENERALIZATION SUMMARY ==========")
    print(f"AMC Found: {amc_detected}")
    print(f"Funds Found: {len(unique_funds)}")
    print(f"Holdings Found: {total_holdings}")
    print(f"Sector Coverage: {sector_coverage}%")
    
    # Save confidence metrics
    summary = {
        "amc": amc_detected,
        "funds_found": len(unique_funds),
        "holdings_found": total_holdings,
        "sector_coverage": sector_coverage,
        "unknown_sector_rows": unknown_sector_rows,
        "parser_version": "v1"
    }
    summary_path = pdf_path.with_suffix(".summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
        
    print(f"\nConfidence metrics saved to: {summary_path}")

if __name__ == "__main__":
    main()
