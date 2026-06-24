import sys
from pathlib import Path
import fitz
from predict_portfolio import is_portfolio_page, clean_portfolio_text, is_percentage, is_sector, KNOWN_SECTORS_LOWER

def debug_icici():
    pdf_path = Path("../raw/factsheets/icici/ICICI_001.pdf")
    doc = fitz.open(pdf_path)
    
    all_cleaned_lines = []
    for page_num, page in enumerate(doc, start=1):
        text = page.get_text("text")
        if is_portfolio_page(text):
            page_content = f"--- PAGE {page_num} PORTFOLIO ---\n{text}"
            all_cleaned_lines.extend(clean_portfolio_text(page_content))
            
    with open("icici_cleaned_dump.txt", "w", encoding="utf-8") as f:
        for line in all_cleaned_lines:
            f.write(line + "\n")
            
    stats = {
        "accepted": 0,
        "rejected_no_percentage": 0,
        "rejected_no_sector": 0,
        "rejected_no_company": 0,
        "possible_percentage_misses": 0
    }
    
    # Just to analyze one fund, we'll take the first 500 lines or find a specific fund
    # Let's just process the whole text but print debug info for the first few possible percentages
    
    accumulator = []
    
    print("Sample lines from cleaned text:")
    for i in range(100, 150):
        if i < len(all_cleaned_lines):
            safe_line = all_cleaned_lines[i].encode('ascii', 'replace').decode('ascii')
            print(f"{i}: {safe_line}")
    
    for idx, line in enumerate(all_cleaned_lines):
        line_clean = line.strip()
        
        if not line_clean:
            continue
            
        if line_clean == "PORTFOLIO" or "portfolio as on" in line_clean.lower():
            accumulator = []
            continue
            
        if line_clean in ["EQUITY & EQUITY RELATED", "DEBT & DEBT RELATED", 
                          "UNITS ISSUED BY REIT & INVIT", "Units issued by ReIT",
                          "Government Securities (Central/State)", "Sub Total", "Total"]:
            continue
            
        if ("Company/Instrument" in line_clean or "Industry+" in line_clean or 
            line_clean == "NAV" or line_clean == "% to" or 
            line_clean == "exposure" or line_clean == "of" or line_clean == "Derivative"):
            continue
            
        # Is it a percentage?
        if is_percentage(line_clean):
            if not accumulator:
                stats["rejected_no_company"] += 1
                continue
                
            matched_len = 0
            for length in range(len(accumulator), 0, -1):
                candidate = " ".join(accumulator[-length:])
                if is_sector(candidate):
                    matched_len = length
                    break
                    
            if matched_len == 0 and len(accumulator) >= 2:
                candidate_mashed = accumulator[-2] + " " + accumulator[-1]
                for sector_lower, sector_proper in KNOWN_SECTORS_LOWER.items():
                    if candidate_mashed.lower().endswith(sector_lower):
                        matched_len = -1
                        break
                        
            if matched_len == 0:
                stats["rejected_no_sector"] += 1
                # Print context for failures
                if stats["rejected_no_sector"] < 10:
                    print(f"\n--- REJECTED: NO SECTOR ---")
                    safe_line = line_clean.encode('ascii', 'replace').decode('ascii')
                    print(f"Percentage: {safe_line}")
                    print(f"Accumulator: {[s.encode('ascii', 'replace').decode('ascii') for s in accumulator]}")
                    print(f"Context: {[s.encode('ascii', 'replace').decode('ascii') for s in all_cleaned_lines[max(0, idx-5):idx+5]]}")
            else:
                stats["accepted"] += 1
                
            accumulator = []
        else:
            # Check if it looks like a percentage but was missed
            if "%" in line_clean or any(c.isdigit() for c in line_clean):
                stats["possible_percentage_misses"] += 1
                
            accumulator.append(line_clean)
            
    print("\nExtraction Stats:")
    print(stats)

if __name__ == "__main__":
    debug_icici()
