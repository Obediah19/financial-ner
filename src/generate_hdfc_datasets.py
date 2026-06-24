import json
import re
import sys
from pathlib import Path
from collections import Counter
import fitz

# Reconfigure stdout to prevent encoding errors on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent.parent

def is_header_line(line_text):
    clean = " ".join(line_text.lower().strip().split()).strip("/*•- \t").strip()
    if not clean:
        return True
        
    exact_headers = {
        "company", "instrument", "rating", "industry", "equity", 
        "total", "nav", "sovereign", "sub total", "grand total",
        "value", "growth", "option", "plan", "date", "since",
        "regular", "direct", "idcw", "amount", "invested", "returns"
    }
    if clean in exact_headers:
        return True
        
    # If line is just numbers or decimals, it's header/total junk
    if re.match(r"^\d+\.?\d*\%?$", clean):
        return True
        
    substring_headers = [
        "company/instrument", "company/issuer", "industry+", "industry /rating",
        "industry+ /rating", "% to nav", "% to", "debt holdings", "preference shares",
        "total net assets", "mutual fund", "company name", "equity & equity related",
        "debt & debt related", "units issued by reit", "units issued by invit",
        "units issued by reit & invit", "government securities", "alternative investment fund units",
        "corporate debt market development fund", "cash, cash equivalents", "cash,cash equivalents",
        "net current assets"
    ]
    for sh in substring_headers:
        if sh in clean:
            return True
            
    return False

def build_hdfc_ontologies(processed_dir):
    print("Building HDFC FUND and AMC ontologies...")
    toc_filenames = [
        "hdfc_001_toc.json", "hdfc_002_toc.json", 
        "hdfc_003_toc.json", "hdfc_004_toc.json"
    ]
    
    funds = set()
    amcs = {"HDFC"}
    
    for fname in toc_filenames:
        path = processed_dir / fname
        if not path.exists():
            print(f"Warning: TOC {fname} not found.")
            continue
        with open(path, "r", encoding="utf-8") as f:
            toc_data = json.load(f)
        for fund in toc_data:
            fund_name = fund.get("fund_name")
            if fund_name:
                cleaned_name = " ".join(fund_name.split()).strip()
                funds.add(cleaned_name)
                if cleaned_name.lower().startswith("hdfc"):
                    amcs.add("HDFC")
                    
    print(f"HDFC Ontology built: {len(funds)} funds, {len(amcs)} AMCs.")
    return sorted(list(funds)), sorted(list(amcs))

def find_clean_offsets(raw_text, start_char):
    # Find first character that matches standard alphanumeric or symbols in company names
    left_match = re.search(r"[A-Za-z0-9&().,'\-]", raw_text)
    if not left_match:
        return -1, -1
    start_offset = left_match.start()
    
    # Find last character matching the same
    right_matches = list(re.finditer(r"[A-Za-z0-9&().,'\-]", raw_text))
    if not right_matches:
        return -1, -1
    end_offset = right_matches[-1].end()
    
    return start_char + start_offset, start_char + end_offset

def has_overlap(start, end, accepted_spans):
    for a_start, a_end in accepted_spans:
        if max(start, a_start) < min(end, a_end):
            return True
    return False

def parse_hdfc_pdf(pdf_path, toc_data, sector_ontology, funds, amcs):
    print(f"Parsing HDFC PDF: {pdf_path.name}...")
    doc = fitz.open(pdf_path)
    training_data = []
    
    # Pre-sort sector ontology by length descending to prefer longer matches
    sector_ontology = sorted(sector_ontology, key=len, reverse=True)
    
    for fund in toc_data:
        page_num = fund["page"] - 1
        if page_num < 0 or page_num >= len(doc):
            print(f"  Skipped invalid page {page_num+1} for fund: {fund['fund_name']}")
            continue
            
        try:
            page = doc.load_page(page_num)
            text = page.get_text("text")
        except Exception as e:
            print(f"  Error loading page {page_num+1}: {e}")
            continue
            
        raw_lines = text.splitlines()
        
        # Sequentially map line character positions in raw text
        line_positions = []
        current_idx = 0
        for line in raw_lines:
            stripped = line.strip()
            if not stripped:
                line_positions.append((-1, -1))
                continue
            idx = text.find(line, current_idx)
            if idx != -1:
                line_positions.append((idx, idx + len(line)))
                current_idx = idx + len(line)
            else:
                line_positions.append((-1, -1))
                
        # Find portfolio start in lines
        start_idx = -1
        for idx, line in enumerate(raw_lines):
            line_clean = line.strip().upper()
            if line_clean in ["EQUITY & EQUITY RELATED", "COMPANY/INSTRUMENT", "PORTFOLIO", "COMPANY/ISSUER", "COMPANY"]:
                start_idx = idx
                break
                
        if start_idx == -1:
            # Fallback to scanning all lines if start keyword not found
            start_idx = 0
            
        entities = []
        accepted_spans = []
        
        # Partition lines into blocks ending with decimal percentage strings
        current_block_indices = []
        
        for i in range(start_idx + 1, len(raw_lines)):
            line = raw_lines[i].strip()
            if not line:
                continue
                
            # Stop if total / footer section is reached
            if any(k in line.upper() for k in ["TOTAL NET ASSETS", "TOTAL EXPENSE RATIO", "PORTFOLIO TURNOVER"]):
                break
                
            # If percentage line (decimal e.g. 8.90 or 0.42)
            if re.match(r"^\d+\.\d+$", line) and 0.01 <= float(line) <= 25.0:
                pct_start, pct_end = line_positions[i]
                if pct_start == -1:
                    current_block_indices = []
                    continue
                    
                # Clean block to filter out header keywords
                clean_indices = []
                for idx in current_block_indices:
                    line_text = raw_lines[idx].strip()
                    if line_positions[idx][0] != -1 and not is_header_line(line_text):
                        clean_indices.append(idx)
                        
                if not clean_indices:
                    current_block_indices = []
                    continue
                    
                block_start_char = line_positions[clean_indices[0]][0]
                block_end_char = line_positions[clean_indices[-1]][1]
                block_text = text[block_start_char:block_end_char]
                
                # Match sector case-insensitively at the end of the block
                matched_sector = None
                matched_span = None
                comp_start, comp_end = -1, -1
                for sector in sector_ontology:
                    # Match allowing newlines and whitespace
                    pattern = r"\s*".join(re.escape(w) for w in sector.split()) + r"\s*$"
                    match = re.search(pattern, block_text, re.IGNORECASE)
                    if match:
                        matched_sector = sector
                        matched_span = (block_start_char + match.start(), block_start_char + match.end())
                        
                        # Substring before sector is company
                        company_raw = block_text[:match.start()]
                        comp_lines = [l.strip() for l in company_raw.splitlines() if l.strip()]
                        
                        if comp_lines:
                            if len(comp_lines) > 2:
                                if is_header_line(comp_lines[-2]) or re.match(r"^[^a-zA-Z0-9]+$", comp_lines[-2]):
                                    comp_lines = comp_lines[-1:]
                                else:
                                    comp_lines = comp_lines[-2:]
                            
                            first_line = comp_lines[0]
                            idx_in_block = block_text.rfind(first_line, 0, match.start())
                            if idx_in_block != -1:
                                comp_start = block_start_char + idx_in_block
                                comp_end = block_start_char + match.start()
                            else:
                                comp_start, comp_end = find_clean_offsets(company_raw, block_start_char)
                        else:
                            comp_start, comp_end = -1, -1
                        break
                        
                if matched_sector and comp_start != -1:
                    # Trim COMPANY
                    c_start, c_end = comp_start, comp_end
                    while c_start < c_end and text[c_start].isspace():
                        c_start += 1
                    while c_end > c_start and text[c_end-1].isspace():
                        c_end -= 1
                        
                    # Trim SECTOR
                    s_start, s_end = matched_span[0], matched_span[1]
                    while s_start < s_end and text[s_start].isspace():
                        s_start += 1
                    while s_end > s_start and text[s_end-1].isspace():
                        s_end -= 1
                        
                    # Trim PERCENTAGE
                    p_start, p_end = pct_start, pct_end
                    while p_start < p_end and text[p_start].isspace():
                        p_start += 1
                    while p_end > p_start and text[p_end-1].isspace():
                        p_end -= 1
                        
                    # Append entities
                    entities.append((c_start, c_end, "COMPANY"))
                    entities.append((s_start, s_end, "SECTOR"))
                    entities.append((p_start, p_end, "PERCENTAGE"))
                    
                    accepted_spans.append((c_start, c_end))
                    accepted_spans.append((s_start, s_end))
                    accepted_spans.append((p_start, p_end))
                    
                current_block_indices = []
            else:
                current_block_indices.append(i)
                
        # 3. Match FUND and AMC spans
        # FUND Matching
        fund_candidates = []
        for f in funds:
            pattern = ""
            if f[0].isalnum():
                pattern += r"\b"
            pattern += re.escape(f)
            if f[-1].isalnum():
                pattern += r"\b"
            for m in re.finditer(pattern, text, re.IGNORECASE):
                s, e = m.start(), m.end()
                while s < e and text[s].isspace():
                    s += 1
                while e > s and text[e-1].isspace():
                    e -= 1
                fund_candidates.append((s, e, "FUND"))
        
        fund_candidates = sorted(fund_candidates, key=lambda x: x[1] - x[0], reverse=True)
        for start, end, label in fund_candidates:
            if not has_overlap(start, end, accepted_spans):
                entities.append((start, end, label))
                accepted_spans.append((start, end))
                
        # AMC Matching
        amc_candidates = []
        for amc in amcs:
            pattern = ""
            if amc[0].isalnum():
                pattern += r"\b"
            pattern += re.escape(amc)
            if amc[-1].isalnum():
                pattern += r"\b"
            for m in re.finditer(pattern, text, re.IGNORECASE):
                s, e = m.start(), m.end()
                while s < e and text[s].isspace():
                    s += 1
                while e > s and text[e-1].isspace():
                    e -= 1
                amc_candidates.append((s, e, "AMC"))
                
        amc_candidates = sorted(amc_candidates, key=lambda x: x[1] - x[0], reverse=True)
        for start, end, label in amc_candidates:
            if not has_overlap(start, end, accepted_spans):
                entities.append((start, end, label))
                accepted_spans.append((start, end))
                
        # Sort and deduplicate
        entities = sorted(list(set(entities)), key=lambda x: x[0])
        
        # Verify no overlaps
        final_entities = []
        last_end = -1
        for s, e, l in entities:
            if s >= last_end:
                final_entities.append([s, e, l])
                last_end = e
                
        training_data.append((text, {"entities": final_entities}))
        
    return training_data

def run_hdfc_validation(dataset_path, pdf_name, reports_dir):
    print(f"Validating HDFC dataset: {dataset_path.name}...")
    with open(dataset_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    failures = []
    total_examples = len(data)
    company_entities = []
    pct_entities = []
    sector_entities = []
    fund_entities = []
    amc_entities = []
    
    bad_fragments = {
        "ltd", "limited", "company ltd", "company limited", "finance", "banks",
        "power", "products", "services", "trust", "fund", "category", "scheme"
    }
    
    def is_obvious_heading(entity):
        entity_clean = entity.strip().upper()
        bad_headings = {
            "PORTFOLIO", "TOP TEN HOLDINGS", "BENCHMARK", "RISKOMETER", 
            "CATEGORY", "SCHEME", "EQUITY", "DEBT HOLDINGS", "TREPS", 
            "GRAND TOTAL", "TOTAL"
        }
        for bh in bad_headings:
            if bh == entity_clean or entity_clean.startswith(bh) or entity_clean.endswith(bh):
                return True
        return False
        
    for text, annotations in data:
        ents = annotations.get("entities", [])
        for start, end, label in ents:
            ent_text = text[start:end].strip()
            if label == "COMPANY":
                company_entities.append(ent_text)
                if len(ent_text) < 5:
                    failures.append(f"Short COMPANY entity: {repr(ent_text)}")
                if ent_text.rstrip(".").strip().lower() in bad_fragments:
                    failures.append(f"COMPANY matches bad fragment: {repr(ent_text)}")
                if is_obvious_heading(ent_text):
                    failures.append(f"COMPANY matches obvious heading: {repr(ent_text)}")
            elif label == "PERCENTAGE":
                pct_entities.append(ent_text)
            elif label == "SECTOR":
                sector_entities.append(ent_text)
            elif label == "FUND":
                fund_entities.append(ent_text)
            elif label == "AMC":
                amc_entities.append(ent_text)
                
    if total_examples < 20:
        failures.append(f"Total examples ({total_examples}) < 20")
    if len(company_entities) == 0:
        failures.append("No COMPANY entities found.")
    if len(pct_entities) == 0:
        failures.append("No PERCENTAGE entities found.")
        
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_file = reports_dir / f"{pdf_name}_inspection_report.txt"
    
    with open(report_file, "w", encoding="utf-8") as rf:
        rf.write(f"HDFC V8A Dataset Inspection Report: {pdf_name}\n")
        rf.write("="*60 + "\n\n")
        rf.write(f"Total Examples: {total_examples}\n")
        rf.write(f"Total COMPANY Entities: {len(company_entities)}\n")
        rf.write(f"Total PERCENTAGE Entities: {len(pct_entities)}\n")
        rf.write(f"Total SECTOR Entities: {len(sector_entities)}\n")
        rf.write(f"Total FUND Entities: {len(fund_entities)}\n")
        rf.write(f"Total AMC Entities: {len(amc_entities)}\n\n")
        
        rf.write("Validation Status:\n")
        rf.write("-"*30 + "\n")
        if failures:
            rf.write("  FAILED with warnings/failures:\n")
            for fail in sorted(list(set(failures)))[:20]:
                rf.write(f"    - {fail}\n")
        else:
            rf.write("  PASSED all checklist checks.\n")
        rf.write("\n")
        
        rf.write("Top 50 COMPANY Entities:\n")
        rf.write("-"*40 + "\n")
        for company, count in Counter(company_entities).most_common(50):
            rf.write(f"  {count:4d} x {company}\n")
        rf.write("\n")
        
        rf.write("Top 50 SECTOR Entities:\n")
        rf.write("-"*40 + "\n")
        for sector, count in Counter(sector_entities).most_common(50):
            rf.write(f"  {count:4d} x {sector}\n")
        rf.write("\n")
        
        rf.write("Top 50 FUND Entities:\n")
        rf.write("-"*40 + "\n")
        for fund, count in Counter(fund_entities).most_common(50):
            rf.write(f"  {count:4d} x {fund}\n")
            
    print(f"Saved inspection report to {report_file.name}")

def main():
    processed_dir = BASE_DIR / "processed"
    reports_dir = BASE_DIR / "reports"
    
    # 1. Load Sector Ontology
    sector_ontology_path = processed_dir / "sector_ontology.json"
    if not sector_ontology_path.exists():
        print(f"Error: {sector_ontology_path} not found. Run V7/V8A generation first.")
        sys.exit(1)
    with open(sector_ontology_path, "r", encoding="utf-8") as f:
        sector_ontology = json.load(f)
        
    hdfc_sectors = {
        "Healthcare Services",
        "Agricultural, Commercial & Construction Vehicles",
        "Industrial Products",
        "Industrial Manufacturing",
        "Transport Infrastructure",
        "Paper, Forest & Jute Products",
        "Media",
        "Healthcare Equipment & Supplies",
        "Printing & Publication",
        "Tobacco Products",
        "Telecom - Equipment & Accessories"
    }
    sector_ontology = list(set(sector_ontology).union(hdfc_sectors))
        
    # 2. Build HDFC Ontologies
    funds, amcs = build_hdfc_ontologies(processed_dir)
    
    # 3. Generate HDFC datasets
    hdfc_files = ["HDFC_001", "HDFC_002", "HDFC_003", "HDFC_004"]
    for prefix in hdfc_files:
        pdf_path = BASE_DIR / "raw" / "factsheets" / "hdfc" / f"{prefix}.pdf"
        toc_path = processed_dir / f"{prefix.lower()}_toc.json"
        output_path = processed_dir / f"spacy_training_{prefix.lower()}.json"
        
        if not pdf_path.exists() or not toc_path.exists():
            print(f"Warning: PDF or TOC not found for {prefix}. Skipping.")
            continue
            
        with open(toc_path, "r", encoding="utf-8") as f:
            toc_data = json.load(f)
            
        training_data = parse_hdfc_pdf(pdf_path, toc_data, sector_ontology, funds, amcs)
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(training_data, f, indent=2, ensure_ascii=False)
        print(f"Generated {output_path.name} with {len(training_data)} examples.")
        
        # Validate and generate inspection report
        run_hdfc_validation(output_path, prefix, reports_dir)

if __name__ == "__main__":
    main()
