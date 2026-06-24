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

def strip_ratings_and_junk(company_name):
    # Strip common ratings at the end of the line
    company_name = re.sub(r"\b(?:CRISIL|\[ICRA\]|ICRA|IND|CARE|FITCH|SOVEREIGN)\s+[A-Z0-9+\-]+", "", company_name, flags=re.IGNORECASE)
    # Strip isolated rating terms
    company_name = re.sub(r"\b(?:AAA|AA\+|AA|AA-|A1\+|A1|A-1\+|SOVEREIGN)\b", "", company_name, flags=re.IGNORECASE)
    # Strip trailing numbers/percentages
    company_name = re.sub(r"\s+\d+\.\d+\%?$", "", company_name)
    # Strip brackets
    company_name = re.sub(r"\[.*?\]", "", company_name)
    return company_name.strip()

def has_overlap(start, end, accepted_spans):
    for a_start, a_end in accepted_spans:
        if max(start, a_start) < min(end, a_end):
            return True
    return False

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
    "indianrailwaycatering&tourism": "Consumer Services",
    # Nippon specific fallbacks
    "adobe": "IT - Software",
    "amazoncom": "Retailing",
    "qualcomm": "IT - Hardware",
    "ecolab": "Chemicals",
    "thyrocaretechnologies": "Healthcare Services",
    "drlalpathlabs": "Healthcare Services",
    "narayanahrudayalaya": "Healthcare Services",
    "surakshadiagnostic": "Healthcare Services",
    "fortishealthcare": "Healthcare Services"
}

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
        "spacy_training_hdfc_004.json",
        "spacy_training_sbi_001.json",
        "spacy_training_sbi_002.json",
        "spacy_training_sbi_003.json",
        "spacy_training_sbi_004.json"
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

def load_sector_ontology():
    path = processed_dir / "sector_ontology.json"
    ontology = set()
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        ontology.update(s.strip().lower() for s in data)
        
    extra_sectors = {
        "aerospace & defense", "agricultural food & other products", "auto components", 
        "automobiles", "banks", "beverages", "capital markets", "cement & cement products", 
        "chemicals & petrochemicals", "commercial services & supplies", "construction", 
        "consumable fuels", "consumer durables", "consumer services", "diversified", 
        "diversified fmcg", "diversified metals", "electrical equipment", "entertainment", 
        "ferrous metals", "fertilizers & agrochemicals", "finance", "financial technology (fintech)", 
        "food products", "gas", "household products", "it - services", "it - software", 
        "insurance", "leisure services", "metals & minerals trading", "minerals & mining", 
        "miscellaneous", "non - ferrous metals", "oil", "personal products", "petroleum products", 
        "pharmaceuticals & biotechnology", "power", "realty", "retailing", "telecom - services", 
        "textiles & apparels", "transport services", "industrial products", "industrial manufacturing",
        "textiles", "chemicals", "metals & mining", "paper, forest & jute products", "tobacco products",
        "agricultural, commercial & construction vehicles", "transport infrastructure", "healthcare services"
    }
    ontology.update(extra_sectors)
    return ontology

def is_sector_name(line_text, sector_ontology):
    clean = " ".join(line_text.strip().lower().split()).rstrip("*").strip()
    return clean in sector_ontology

def build_nippon_ontologies():
    print("Building Nippon FUND ontology from TOC files...")
    funds = set()
    for j in [1, 2, 3, 4]:
        toc_path = processed_dir / f"nippon_00{j}_toc.json"
        if not toc_path.exists():
            continue
        with open(toc_path, "r", encoding="utf-8") as f:
            toc = json.load(f)
        for fund in toc:
            funds.add(" ".join(fund["fund_name"].split()).strip())
    print(f"Nippon Fund Ontology built: {len(funds)} funds.")
    return sorted(list(funds)), ["Nippon India", "Nippon"]

def parse_nippon_pdf(pdf_path, toc_data, sector_ontology, company_to_sector, funds, amcs):
    print(f"Parsing Nippon PDF: {pdf_path.name}...")
    doc = fitz.open(pdf_path)
    training_data = []
    
    # Pre-cache page texts
    page_cache = []
    for page in doc:
        text = page.get_text("text")
        page_cache.append(text)
        
    percentage_regex = re.compile(r"^\-?\d+\.\d+\%?$", re.IGNORECASE)
    
    stop_keywords = [
        "TREASURY BILLS", "GOVERNMENT SECURITIES", "MUTUAL FUND UNITS", 
        "CASH, CASH EQUIVALENTS", "NON CONVERTIBLE DEBENTURES", "DEBENTURES", 
        "BONDS", "CERTIFICATE OF DEPOSITS", "CERTIFICATE OF DEPOSIT", "ZERO COUPON BONDS", "ZERO COUPON BOND", "STATE DEVELOPMENT LOANS",
        "PREFERENCE SHARES", "RIGHTS", "ALTERNATIVE INVESTMENT FUND UNITS",
        "COMPOSITION BY ASSETS", "AVERAGE MATURITY", "MODIFIED DURATION",
        "COMPOSITION BY RATINGS", "SNAPSHOT OF DEBT", "SCHEME NAME", "ISSUER NAME", "RATING CLASS",
        "REG-PLAN-IDCW", "REG-PLAN-GROWTH", "DIR-PLAN-IDCW", "DIR-PLAN-GROWTH", "CORPORATE DEBT",
        "MONEY MARKET", "OTHER ASSETS", "BENCHMARK", "AAUM FOR THE MONTH",
        "EQUITY LESS THAN 1% OF CORPUS", "CASH AND OTHER RECEIVABLES", "GRAND TOTAL", "TOTAL",
        "CASH & OTHER RECEIVABLES", "MUTUAL FUND UNITS", "SUB TOTAL", "SUB-TOTAL",
        "COMMERCIAL PAPER", "COMMERCIAL PAPERS", "CORPORATE BOND", "CORPORATE BONDS", "GOVERNMENT BOND", "GOVERNMENT BONDS", "STATE GOVERNMENT BOND", "STATE GOVERNMENT BONDS",
        "PTC", "PASS THROUGH CERTIFICATE", "PASS THROUGH CERTIFICATES", "CERTIFICATE OF DEPOSIT (CDS)", "CORPORATE DEBT MARKET", "DEBT HOLDINGS", "MONEY MARKET INSTRUMENTS"
    ]
    
    headers_to_skip = [
        "STOCK NAME", "TOTAL AUM", "RATING", "ISSUER NAME", "DERIVATIVES", "OF AUM", 
        "PORTFOLIO", "EQUITY SHARES", "EQUITY & EQUITY RELATED", "EQUITY", "COMPANY/ISSUER", "% OF ASSETS", "COMPANY / ISSUER",
        "YIELD TO MATURITY", "YTM", "MODIFIED DURATION", "MACAULAY DURATION", "AVERAGE MATURITY"
    ]
    
    debt_keywords = {
        "goi", "gov", "sdl", "t-bill", "sovereign", "treasury", "bond", "bonds", 
        "gilt", "g-sec", "cash", "net current", "liquid", "call money", 
        "certificate of deposit", "sov", "reit", "invit", "index", "future", 
        "option", "debenture", "debentures", "bill of exchange", "treps"
    }
    
    for fund in toc_data:
        page_num = fund["page"]
        page_idx = page_num - 1
        if page_idx < 0 or page_idx >= len(doc):
            print(f"  Skipped invalid page {page_num} for fund: {fund['fund_name']}")
            continue
            
        text = page_cache[page_idx]
        raw_lines = text.splitlines()
        
        # Check if the page is a debt fund page
        is_debt_fund = False
        for dm in ["average maturity", "macaulay duration", "modified duration"]:
            if dm in text.lower():
                is_debt_fund = True
                break
                
        # Find start
        start_idx = -1
        if not is_debt_fund:
            for idx, line in enumerate(raw_lines):
                if "portfolio as on" in line.lower():
                    start_idx = idx
                    break
                
        if start_idx == -1:
            reconstructed_text = text
            entities = []
            accepted_spans = []
        else:
            extracted_stocks = []
            stop_line_idx = len(raw_lines)
            active_sector = "Unknown"
            
            # Partition lines into blocks ending with decimal percentage strings
            current_block_lines = []
            
            i = start_idx + 1
            while i < len(raw_lines):
                line = raw_lines[i].strip()
                if not line:
                    i += 1
                    continue
                    
                line_upper = line.upper()
                if any(sk in line_upper for sk in stop_keywords) or line_upper == "TOTAL":
                    stop_line_idx = i
                    break
                    
                if any(h in line_upper for h in headers_to_skip):
                    i += 1
                    continue
                    
                # If percentage line
                if percentage_regex.match(line) and 0.01 <= abs(float(line.replace("%", ""))) <= 99.0:
                    if current_block_lines:
                        # Clean lines in current block
                        clean_block = []
                        for cbl in current_block_lines:
                            cbl_clean = cbl.strip()
                            if cbl_clean and not any(h in cbl_clean.upper() for h in headers_to_skip):
                                clean_block.append(cbl_clean)
                                
                        if clean_block:
                            if len(clean_block) == 1:
                                comp = clean_block[0]
                                sect = active_sector
                            else:
                                # Case A: Sector is first element (Style 1 - industry headers)
                                if is_sector_name(clean_block[0], sector_ontology):
                                    sect = clean_block[0]
                                    active_sector = sect
                                    comp = " ".join(clean_block[1:])
                                # Case B: Sector is last element (Style 2 - industry columns)
                                elif is_sector_name(clean_block[-1], sector_ontology):
                                    sect = clean_block[-1]
                                    active_sector = sect
                                    comp = " ".join(clean_block[:-1])
                                # Case C: No sector in block (continuation under active sector)
                                else:
                                    comp = " ".join(clean_block)
                                    sect = active_sector
                                    
                            comp = strip_ratings_and_junk(comp)
                            if comp.endswith("*"):
                                comp = comp[:-1].strip()
                            if comp.endswith("."):
                                comp = comp[:-1].strip()
                                
                            # Exclude debt / bonds / cash / REITs / options
                            if not any(dk in comp.lower() for dk in debt_keywords):
                                if len(comp) >= 3 and not any(x in comp.lower() for x in ["total", "grand total", "cash", "treasury"]):
                                    # Fallback lookup for Unknown or Others sectors
                                    if sect == "Unknown" or not sect or len(sect) < 3:
                                        norm_c = clean_company_name(comp)
                                        fb_sect = company_to_sector.get(norm_c)
                                        if not fb_sect:
                                            fb_sect = STATIC_SECTOR_MAPPING.get(norm_c)
                                        if not fb_sect:
                                            fb_sect = map_by_rules(comp)
                                        if fb_sect:
                                            sect = fb_sect
                                            
                                    # Match standard sector ontology names if possible
                                    sect_clean = sect.strip()
                                    for s_ont in sector_ontology:
                                        if sect_clean.lower() == s_ont.lower():
                                            sect_clean = s_ont
                                            break
                                    extracted_stocks.append((comp, sect_clean, line))
                        current_block_lines = []
                else:
                    current_block_lines.append(line)
                i += 1
                
            if not extracted_stocks:
                reconstructed_text = text
                entities = []
                accepted_spans = []
            else:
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
                    c_left = len(comp) - len(comp.lstrip())
                    c_right = len(comp) - len(comp.rstrip())
                    entities.append([c_start + c_left, c_end - c_right, "COMPANY"])
                    
                    # SECTOR offset
                    s_start = c_end + 1
                    s_end = s_start + len(sect)
                    s_left = len(sect) - len(sect.lstrip())
                    s_right = len(sect) - len(sect.rstrip())
                    entities.append([s_start + s_left, s_end - s_right, "SECTOR"])
                    
                    # PERCENTAGE offset
                    p_start = s_end + 1
                    p_end = p_start + len(pct)
                    p_left = len(pct) - len(pct.lstrip())
                    p_right = len(pct) - len(pct.rstrip())
                    entities.append([p_start + p_left, p_end - p_right, "PERCENTAGE"])
                    
                    holdings_lines.append(comp_block)
                    current_offset += len(comp_block)
                    
                holdings_string = "".join(holdings_lines)
                reconstructed_text = header_text + holdings_string + footer_text
                accepted_spans = [(s, e) for s, e, l in entities]
                
        # Match FUND and AMC spans
        fund_candidates = []
        for f in funds:
            pattern = ""
            if f[0].isalnum():
                pattern += r"\b"
            pattern += re.escape(f)
            if f[-1].isalnum():
                pattern += r"\b"
            for m in re.finditer(pattern, reconstructed_text, re.IGNORECASE):
                s, e = m.start(), m.end()
                while s < e and reconstructed_text[s].isspace():
                    s += 1
                while e > s and reconstructed_text[e - 1].isspace():
                    e -= 1
                fund_candidates.append((s, e, "FUND"))
                
        fund_candidates = sorted(fund_candidates, key=lambda x: x[1] - x[0], reverse=True)
        for start, end, label in fund_candidates:
            if not has_overlap(start, end, accepted_spans):
                entities.append([start, end, label])
                accepted_spans.append((start, end))
                
        amc_candidates = []
        for amc in amcs:
            pattern = ""
            if amc[0].isalnum():
                pattern += r"\b"
            pattern += re.escape(amc)
            if amc[-1].isalnum():
                pattern += r"\b"
            for m in re.finditer(pattern, reconstructed_text, re.IGNORECASE):
                s, e = m.start(), m.end()
                while s < e and reconstructed_text[s].isspace():
                    s += 1
                while e > s and reconstructed_text[e - 1].isspace():
                    e -= 1
                amc_candidates.append((s, e, "AMC"))
                
        amc_candidates = sorted(amc_candidates, key=lambda x: x[1] - x[0], reverse=True)
        for start, end, label in amc_candidates:
            if not has_overlap(start, end, accepted_spans):
                entities.append([start, end, label])
                accepted_spans.append((start, end))
                
        entities = sorted(entities, key=lambda x: x[0])
        training_data.append((reconstructed_text, {"entities": entities}))
        
    return training_data

def run_nippon_validation(dataset_path, pdf_name, reports_dir):
    print(f"Validating Nippon dataset: {dataset_path.name}...")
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
        
        comp_count = sum(1 for s, e, l in ents if l == "COMPANY")
        sect_count = sum(1 for s, e, l in ents if l == "SECTOR")
        pct_count = sum(1 for s, e, l in ents if l == "PERCENTAGE")
        
        if not (comp_count == sect_count == pct_count):
            failures.append(f"Entity count mismatch in example: COMPANY ({comp_count}) != SECTOR ({sect_count}) != PERCENTAGE ({pct_count})")
            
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
        rf.write(f"Nippon V8A/V9 Dataset Inspection Report: {pdf_name}\n")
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
    company_to_sector = harvest_company_to_sector()
    sector_ontology = load_sector_ontology()
    funds, amcs = build_nippon_ontologies()
    
    nippon_files = ["NIPPON_001", "NIPPON_002", "NIPPON_003", "NIPPON_004"]
    for prefix in nippon_files:
        pdf_path = BASE_DIR / "raw" / "factsheets" / "nippon" / f"{prefix}.pdf"
        toc_path = processed_dir / f"{prefix.lower()}_toc.json"
        output_path = processed_dir / f"spacy_training_{prefix.lower()}.json"
        
        if not pdf_path.exists() or not toc_path.exists():
            print(f"Warning: PDF or TOC not found for {prefix}. Skipping.")
            continue
            
        with open(toc_path, "r", encoding="utf-8") as f:
            toc_data = json.load(f)
            
        training_data = parse_nippon_pdf(pdf_path, toc_data, sector_ontology, company_to_sector, funds, amcs)
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(training_data, f, indent=2, ensure_ascii=False)
        print(f"Generated {output_path.name} with {len(training_data)} examples.")
        
        run_nippon_validation(output_path, prefix, reports_dir)

if __name__ == "__main__":
    main()
