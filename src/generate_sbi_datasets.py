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
processed_dir = BASE_DIR / "processed"
reports_dir = BASE_DIR / "reports"

audit = Counter()
rule_assigned = []
unresolved = []

STATIC_SECTOR_MAPPING = {
    "asahiindiaglass": "Consumer Durables",
    "belriseindustries": "Auto Components",
    "bergerpaints": "Consumer Durables",
    "cclproducts": "Fast Moving Consumer Goods",
    "campusactivewear": "Consumer Durables",
    "canararobecoassetmanagement": "Financial Services",
    "cholamandalamfinancialholdings": "Financial Services",
    "dalmiabharat": "Construction Materials",
    "disaindia": "Capital Goods",
    "disa": "Capital Goods",
    "eidparry": "Chemicals",
    "elgiequipments": "Capital Goods",
    "esabindia": "Capital Goods",
    "esab": "Capital Goods",
    "elinelectronics": "Consumer Durables",
    "emudhra": "IT - Software",
    "flairwritingindustries": "Consumer Durables",
    "fractalanalytics": "IT - Software",
    "gofashion": "Retailing",
    "ganeshaecosphere": "Textiles",
    "garwaretechnicalfibres": "Textiles",
    "godrejseeds": "Fast Moving Consumer Goods",
    "graphiteindia": "Industrial Products",
    "graphite": "Industrial Products",
    "heg": "Industrial Products",
    "happiestmindstechnologies": "IT - Software",
    "hatsunagroproduct": "Fast Moving Consumer Goods",
    "hawkinscookers": "Consumer Durables",
    "kingfasciencetechnology": "Chemicals",
    "nazaratechnologies": "Media, Entertainment & Publication",
    "nephrocarehealthservice": "Healthcare Services",
    "network18mediainvestments": "Media, Entertainment & Publication",
    "polymedicure": "Healthcare Equipment & Supplies",
    "prismjohnson": "Construction Materials",
    "rajratanglobalwire": "Industrial Products",
    "rallisindia": "Chemicals",
    "rallis": "Chemicals",
    "relaxofootwears": "Consumer Durables",
    "routemobile": "Telecom - Services",
    "saisilkskalamandir": "Retailing",
    "sanofi": "Pharmaceuticals & Biotechnology",
    "sheelafoam": "Consumer Durables",
    "stanleylifestyles": "Consumer Durables",
    "ttkprestige": "Consumer Durables",
    "thangamayiljewellery": "Consumer Durables",
    "vipindustries": "Consumer Durables",
    "vstindustries": "Tobacco Products",
    "wendt": "Industrial Products",
    "zfcommercialvehiclecontrolsystems": "Auto Components",
    "alphabet": "IT - Software",
    "microsoft": "IT - Software",
    "nvidia": "IT - Hardware",
    "lonzagroup": "Pharmaceuticals & Biotechnology",
    "cognizanttechnologysolutions": "IT - Software",
    "epamsystems": "IT - Software",
    "indianrailwaycatering": "Consumer Services",
    "sanathantextiles": "Textiles",
    "pakka": "Paper, Forest & Jute Products",
    "patanjalifoods": "Fast Moving Consumer Goods",
    "nexusselecttrust": "Realty",
    "mindspacebusinessparksreit": "Realty",
    "cubehighwaystrust": "Transport Infrastructure",
    "jyothylabs": "Fast Moving Consumer Goods",
    "kalpataru": "Construction",
    "avansefinancialservices": "Financial Services",
    "godrejseeds&genetics": "Fast Moving Consumer Goods",
    "jmfinancialservices": "Capital Markets",
    "jmfinancialservicesltdaa": "Capital Markets",
    "motilaloswalfinvest": "Financial Services",
    "nabard": "Financial Services",
    "nabardaaa": "Financial Services",
    "physicswallah": "Consumer Services",
    "pinelabs": "Financial Services",
    "recltdaaa": "Financial Services",
    "ongcpetroadditions": "Chemicals",
    "procter&gamblehygiene&health": "Fast Moving Consumer Goods",
    "kingfascience&technology": "Chemicals",
    "indianrailwaycatering&tourism": "Consumer Services"
}

def strip_ratings_and_junk(company_name):
    # Strip common ratings at the end of the line
    company_name = re.sub(r"\b(?:CRISIL|\[ICRA\]|ICRA|IND|CARE|FITCH|SOVEREIGN)\s+[A-Z0-9+\-]+", "", company_name, flags=re.IGNORECASE)
    # Strip isolated rating terms
    company_name = re.sub(r"\b(?:AAA|AA\+|AA|AA-|A1\+|A1|A-1\+|SOVEREIGN)\b", "", company_name, flags=re.IGNORECASE)
    # Strip trailing numbers/percentages (like "0.58" or "1.65" or "1.54")
    company_name = re.sub(r"\s+\d+\.\d+\%?$", "", company_name)
    # Strip brackets
    company_name = re.sub(r"\[.*?\]", "", company_name)
    return company_name.strip()

def clean_company_name(name):
    name = name.lower()
    name = name.replace(" and ", "&").replace(" & ", "&")
    name = " ".join(name.split())
    name = re.sub(r"[^a-z0-9&]", "", name)
    suffixes = ["limited", "ltd", "corporation", "corp", "company", "co", "india", "pvt", "private", "inc"]
    changed = True
    while changed:
        changed = False
        for s in suffixes:
            if name.endswith(s):
                name = name[:-len(s)]
                changed = True
    return name.strip()

def map_by_rules(name):
    n = name.lower()
    if any(x in n for x in ["bank"]):
        return "Banks"
    if any(x in n for x in ["housing finance", "home finance"]):
        return "Financial Services"
    if any(x in n for x in ["securities", "rating", "depository", "capital"]):
        return "Capital Markets"
    if any(x in n for x in ["finance", "fincorp", "credit", "card", "wam", "wealth", "asset reconstruction"]):
        return "Financial Services"
    if any(x in n for x in ["cement"]):
        return "Construction Materials"
    if any(x in n for x in ["insurance"]):
        return "Insurance"
    if any(x in n for x in ["hotel", "holiday", "restaurant"]):
        return "Consumer Services"
    if any(x in n for x in ["biotech", "biosciences", "pharma", "laboratories", "lifesciences"]):
        return "Pharmaceuticals & Biotechnology"
    if any(x in n for x in ["automotive", "axles", "clayton", "minda", "castalloy", "motors", "tyre", "wheel"]):
        return "Auto Components" if "motors" not in n else "Automobiles"
    if any(x in n for x in ["telecom", "teleservices", "sanchar", "telephone", "airtel"]):
        return "Telecommunication"
    if any(x in n for x in ["power", "renewable", "energy"]):
        return "Power"
    if any(x in n for x in ["properties", "realty", "housing", "lifespace", "projects", "construction", "infra", "engineering", "infrastructure"]):
        return "Construction" if any(x in n for x in ["projects", "infra", "construction", "engineering", "infrastructure"]) else "Realty"
    if any(x in n for x in ["steel", "metals", "metal", "aluminium", "zinc", "iron"]):
        return "Metals & Mining"
    if any(x in n for x in ["chemical", "organics", "biotech"]):
        return "Chemicals"
    if any(x in n for x in ["retail", "supermarts", "ecommerce"]):
        return "Retailing"
    return None

def harvest_company_to_sector():
    print("Harvesting company-to-sector mappings from existing datasets...")
    company_to_sector = {}
    files = [
        "spacy_training_data_v8a.json",
        "spacy_training_hdfc_001.json",
        "spacy_training_hdfc_002.json",
        "spacy_training_hdfc_003.json",
        "spacy_training_hdfc_004.json"
    ]
    for filename in files:
        filepath = processed_dir / filename
        if not filepath.exists():
            continue
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        for text, ann in data:
            entities = sorted(ann.get("entities", []), key=lambda x: x[0])
            for i, (s1, e1, l1) in enumerate(entities):
                if l1 == "COMPANY":
                    comp_name = text[s1:e1].strip()
                    comp_clean_no_prefix = re.sub(r"^[0-9.+\-%\s\n]+", "", comp_name).strip()
                    norm_comp = clean_company_name(comp_clean_no_prefix)
                    if not norm_comp:
                        continue
                    
                    # Find closest SECTOR within 100 chars
                    best_sector = None
                    min_dist = 999999
                    for s2, e2, l2 in entities:
                        if l2 == "SECTOR":
                            dist = abs(s2 - e1)
                            if dist < min_dist and dist < 100:
                                min_dist = dist
                                best_sector = text[s2:e2].strip()
                    if best_sector:
                        company_to_sector[norm_comp] = " ".join(best_sector.split())
    print(f"Harvested {len(company_to_sector)} unique company-to-sector mappings.")
    return company_to_sector

def find_scheme_page(page_cache, fund_name, toc_page, offset):
    norm_name = re.sub(r"[^a-z0-9]", "", fund_name.lower())
    norm_name = norm_name.replace("and", "").replace("amp", "")
    expected_idx = toc_page + offset
    candidates = []
    
    for i, (text, text_lower, norm_text) in enumerate(page_cache):
        if norm_name in norm_text:
            has_indicators = False
            if "portfolio" in text_lower or "investment objective" in text_lower or "fund details" in text_lower:
                if any(x in text_lower for x in ["exit load", "minimum investment", "quantitative data", "allotment"]):
                    has_indicators = True
            if has_indicators:
                candidates.append(i)
                
    if len(candidates) == 1:
        return candidates[0]
    elif len(candidates) > 1:
        return min(candidates, key=lambda x: abs(x - expected_idx))
    else:
        for i, (text, text_lower, norm_text) in enumerate(page_cache):
            if norm_name in norm_text:
                candidates.append(i)
        if candidates:
            return min(candidates, key=lambda x: abs(x - expected_idx))
        return expected_idx


def has_overlap(start, end, accepted_spans):
    for a_start, a_end in accepted_spans:
        if max(start, a_start) < min(end, a_end):
            return True
    return False

def build_sbi_ontologies():
    print("Building SBI FUND ontology from TOC files...")
    funds = set()
    for j in [1, 2, 3, 4]:
        toc_path = processed_dir / f"sbi_00{j}_toc.json"
        if not toc_path.exists():
            continue
        with open(toc_path, "r", encoding="utf-8") as f:
            toc = json.load(f)
        for fund in toc:
            funds.add(" ".join(fund["fund_name"].split()).strip())
    print(f"SBI Fund Ontology built: {len(funds)} funds.")
    return sorted(list(funds)), ["SBI"]

def parse_sbi_pdf(pdf_path, toc_data, company_to_sector, funds, amcs):
    global audit, rule_assigned, unresolved
    print(f"Parsing SBI PDF: {pdf_path.name}...")
    doc = fitz.open(pdf_path)
    training_data = []
    
    # Pre-cache page texts
    page_cache = []
    for page in doc:
        text = page.get_text("text")
        text_lower = text.lower()
        norm_text = re.sub(r"[^a-z0-9]", "", text_lower).replace("and", "").replace("amp", "")
        page_cache.append((text, text_lower, norm_text))
        
    offset = 11 if "SBI_001" in pdf_path.name else 7
    
    for fund in toc_data:
        page_idx = find_scheme_page(page_cache, fund["fund_name"], fund["page"], offset)
        if page_idx < 0 or page_idx >= len(doc):
            print(f"  Skipped invalid page {page_idx} for fund: {fund['fund_name']}")
            continue
            
        text, text_lower, _ = page_cache[page_idx]
        raw_lines = text.splitlines()
        
        # 1. Find the Equity Shares section start
        start_idx = -1
        for idx, line in enumerate(raw_lines):
            if line.strip().upper() in ["EQUITY SHARES", "EQUITY & EQUITY RELATED", "EQUITY"]:
                start_idx = idx
                break
                
        if start_idx == -1:
            # For debt-only or skipped funds, just output raw text with FUND/AMC entities
            # Calculate FUND/AMC annotations below
            reconstructed_text = text
            entities = []
            accepted_spans = []
        else:
            # Parse stocks from the equity shares section
            name_lines = []
            extracted_stocks = []
            stop_line_idx = len(raw_lines)
            
            for i in range(start_idx + 1, len(raw_lines)):
                line = raw_lines[i].strip()
                if not line:
                    continue
                    
                line_upper = line.upper()
                
                # Stop if we hit any debt section headers or footer/total
                stop_keywords = [
                    "TREASURY BILLS", "GOVERNMENT SECURITIES", "MUTUAL FUND UNITS", 
                    "CASH, CASH EQUIVALENTS", "NON CONVERTIBLE DEBENTURES", "DEBENTURES", 
                    "BONDS", "CERTIFICATE OF DEPOSITS", "ZERO COUPON BONDS", "STATE DEVELOPMENT LOANS",
                    "PREFERENCE SHARES", "RIGHTS", "ALTERNATIVE INVESTMENT FUND UNITS",
                    "COMPOSITION BY ASSETS", "AVERAGE MATURITY", "MODIFIED DURATION",
                    "COMPOSITION BY RATINGS", "SNAPSHOT OF DEBT", "SCHEME NAME", "ISSUER NAME", "RATING CLASS",
                    "REG-PLAN-IDCW", "REG-PLAN-GROWTH", "DIR-PLAN-IDCW", "DIR-PLAN-GROWTH", "CORPORATE DEBT",
                    "MONEY MARKET", "OTHER ASSETS", "BENCHMARK", "AAUM FOR THE MONTH"
                ]
                if line_upper == "TOTAL" or any(k in line_upper for k in stop_keywords):
                    stop_line_idx = i
                    break
                    
                # Skip header lines
                headers_to_skip = [
                    "STOCK NAME", "TOTAL AUM", "RATING", "ISSUER NAME", "DERIVATIVES", "OF AUM", 
                    "PORTFOLIO", "EQUITY SHARES", "EQUITY & EQUITY RELATED", "EQUITY"
                ]
                if any(h in line_upper for h in headers_to_skip):
                    continue
                    
                # Skip futures, options, indices
                if "INDEX" in line_upper or "FUTURE" in line_upper or "OPTIDX" in line_upper or re.search(r"\-\d{2}\-[a-zA-Z]{3}\-\d{2}", line):
                    continue
                    
                # Skip mutual funds / ETFs / plans / cash
                if any(x in line_upper for x in ["ETF", "FUND", "GROWTH OPTION", "CASH OPTION", "DIRECT PLAN", "ARBITRAGE"]):
                    continue
                    
                # Skip debt-like lines
                debt_keywords = ["GOI", "GOV", "SDL", "T-BILL", "SOVEREIGN", "TREASURY", "STATE GOVERNMENT", "T-BILLS", "91 DAY", "182 DAY", "364 DAY"]
                if any(dk in line_upper for dk in debt_keywords):
                    continue
                    
                # Check for percentage line
                if re.match(r"^\-?\d+\.\d+\%?\-?$", line):
                    if name_lines:
                        company = " ".join(name_lines).strip()
                        company = strip_ratings_and_junk(company)
                        company = re.sub(r"^[•\-\s#]+", "", company).strip()
                        
                        if len(company) >= 3 and not any(x in company.lower() for x in ["total", "grand total", "cash", "treasury"]):
                            # Strip trailing dot from company name if present
                            if company.endswith("."):
                                company = company[:-1].strip()
                            # Lookup sector
                            norm = clean_company_name(company)
                            if norm in company_to_sector:
                                sect = company_to_sector[norm]
                                audit["HARVESTED"] += 1
                            elif norm in STATIC_SECTOR_MAPPING:
                                sect = STATIC_SECTOR_MAPPING[norm]
                                audit["STATIC"] += 1
                            else:
                                sect = map_by_rules(company)
                                if sect:
                                    audit["RULE"] += 1
                                    rule_assigned.append((company, sect))
                                else:
                                    audit["UNRESOLVED"] += 1
                                    unresolved.append(company)
                                    continue
                            
                            extracted_stocks.append((company, sect, line))
                        name_lines = []
                else:
                    name_lines.append(line)
            
            # Reconstruct the page text
            header_text = "\n".join(raw_lines[:start_idx + 1]) + "\n"
            footer_text = "\n" + "\n".join(raw_lines[stop_line_idx:])
            
            holdings_lines = []
            entities = []
            current_offset = len(header_text)
            
            for comp, sect, pct in extracted_stocks:
                comp_block = f"{comp}\n{sect}\n{pct}\n"
                
                # COMPANY offset
                c_start = current_offset
                c_end = c_start + len(comp)
                entities.append([c_start, c_end, "COMPANY"])
                
                # SECTOR offset
                s_start = c_end + 1  # after \n
                s_end = s_start + len(sect)
                entities.append([s_start, s_end, "SECTOR"])
                
                # PERCENTAGE offset
                p_start = s_end + 1  # after \n
                p_end = p_start + len(pct)
                entities.append([p_start, p_end, "PERCENTAGE"])
                
                holdings_lines.append(comp_block)
                current_offset += len(comp_block)
                
            holdings_string = "".join(holdings_lines)
            reconstructed_text = header_text + holdings_string + footer_text
            accepted_spans = [(s, e) for s, e, l in entities]
            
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
            for m in re.finditer(pattern, reconstructed_text, re.IGNORECASE):
                fund_candidates.append((m.start(), m.end(), "FUND"))
        
        fund_candidates = sorted(fund_candidates, key=lambda x: x[1] - x[0], reverse=True)
        for start, end, label in fund_candidates:
            if not has_overlap(start, end, accepted_spans):
                entities.append([start, end, label])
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
            for m in re.finditer(pattern, reconstructed_text, re.IGNORECASE):
                amc_candidates.append((m.start(), m.end(), "AMC"))
                
        amc_candidates = sorted(amc_candidates, key=lambda x: x[1] - x[0], reverse=True)
        for start, end, label in amc_candidates:
            if not has_overlap(start, end, accepted_spans):
                entities.append([start, end, label])
                accepted_spans.append((start, end))
                
        # Sort all final entities by start position
        entities = sorted(entities, key=lambda x: x[0])
        training_data.append((reconstructed_text, {"entities": entities}))
        
    return training_data

def run_sbi_validation(dataset_path, pdf_name, reports_dir):
    print(f"Validating SBI dataset: {dataset_path.name}...")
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
    
    for text, annotations in data:
        ents = annotations.get("entities", [])
        
        # Verify counts are equal for COMPANY, SECTOR, and PERCENTAGE in each example
        comp_count = sum(1 for s, e, l in ents if l == "COMPANY")
        sect_count = sum(1 for s, e, l in ents if l == "SECTOR")
        pct_count = sum(1 for s, e, l in ents if l == "PERCENTAGE")
        
        if not (comp_count == sect_count == pct_count):
            failures.append(f"Entity count mismatch in example: COMPANY ({comp_count}) != SECTOR ({sect_count}) != PERCENTAGE ({pct_count})")
            
        # Check overlaps
        last_end = -1
        for start, end, label in ents:
            if start < last_end:
                failures.append(f"Overlapping entity detected: {label} span [{start}, {end}] overlaps with previous span ending at {last_end}")
            last_end = end
            
            ent_text = text[start:end].strip()
            if label == "COMPANY":
                company_entities.append(ent_text)
                if len(ent_text) < 3:
                    failures.append(f"Short COMPANY entity: {repr(ent_text)}")
                if ent_text.rstrip(".").strip().lower() in bad_fragments:
                    failures.append(f"COMPANY matches bad fragment: {repr(ent_text)}")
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
        
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_file = reports_dir / f"{pdf_name}_inspection_report.txt"
    
    with open(report_file, "w", encoding="utf-8") as rf:
        rf.write(f"SBI V8A/V9 Dataset Inspection Report: {pdf_name}\n")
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
            rf.write("  PASSED all validation checks.\n")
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
    # 1. Harvest company-to-sector mapping
    company_to_sector = harvest_company_to_sector()
    
    # 2. Build SBI Fund and AMC ontologies
    funds, amcs = build_sbi_ontologies()
    
    # 3. Generate SBI datasets
    sbi_files = ["SBI_001", "SBI_002", "SBI_003", "SBI_004"]
    for prefix in sbi_files:
        pdf_path = BASE_DIR / "raw" / "factsheets" / "sbi" / f"{prefix}.pdf"
        toc_path = processed_dir / f"{prefix.lower()}_toc.json"
        output_path = processed_dir / f"spacy_training_{prefix.lower()}.json"
        
        if not pdf_path.exists() or not toc_path.exists():
            print(f"Warning: PDF or TOC not found for {prefix}. Skipping.")
            continue
            
        with open(toc_path, "r", encoding="utf-8") as f:
            toc_data = json.load(f)
            
        training_data = parse_sbi_pdf(pdf_path, toc_data, company_to_sector, funds, amcs)
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(training_data, f, indent=2, ensure_ascii=False)
        print(f"Generated {output_path.name} with {len(training_data)} examples.")
        
        # Validate and generate inspection report
        run_sbi_validation(output_path, prefix, reports_dir)

    print("\n=== SBI AUDIT ===")
    print(f"Harvested : {audit['HARVESTED']}")
    print(f"Static    : {audit['STATIC']}")
    print(f"Rule      : {audit['RULE']}")
    print(f"Unresolved: {audit['UNRESOLVED']}")

    with open(reports_dir / "sbi_sector_audit.txt", "w", encoding="utf-8") as f:
        f.write("=== COUNTS ===\n")
        # Ensure ordered output matching requirements: HARVESTED, STATIC, RULE, UNRESOLVED
        for k in ["HARVESTED", "STATIC", "RULE", "UNRESOLVED"]:
            f.write(f"{k}: {audit[k]}\n")

        f.write("\n=== RULE ASSIGNED ===\n")
        for company, sector in sorted(rule_assigned):
            f.write(f"{company} -> {sector}\n")

        f.write("\n=== UNRESOLVED ===\n")
        for company in sorted(set(unresolved)):
            f.write(company + "\n")

if __name__ == "__main__":
    main()
