import json
import networkx as nx
from pathlib import Path
import pickle
from dataclasses import dataclass
from rapidfuzz import process, fuzz

BASE_DIR = Path(__file__).resolve().parent.parent

ALIASES = {
    "tcs": "tata consultancy services ltd",
    "infosys": "infosys ltd",
    "hdfc bank": "hdfc bank ltd",
    "icici": "icici bank ltd",
    "reliance": "reliance industries ltd",
    "sbi": "state bank of india",
    "infy": "infosys ltd",
    "bajaj finance": "bajaj finance ltd"
}

@dataclass
class Holding:
    company: str
    sector: str
    percentage: float

def normalize(name: str) -> str:
    """Normalize names (e.g., company names) by lowercasing and standardizing spaces."""
    if not name:
        return ""
    return " ".join(name.lower().split())

def resolve_company_name(G, name: str) -> str:
    if not name:
        return ""
        
    norm_name = normalize(name)
    
    if norm_name in ALIASES:
        return ALIASES[norm_name]
        
    if norm_name in G:
        return norm_name
        
    companies = [n for n, d in G.nodes(data=True) if d.get("fibo_class") == "LegalEntity"]
    if not companies:
        return norm_name
        
    match = process.extractOne(norm_name, companies, scorer=fuzz.WRatio)
    if match and match[1] >= 80: # 80% confidence threshold
        return match[0]
        
    return norm_name
def infer_instrument_type(sector: str) -> str:
    sector_lower = sector.lower()
    if "cash" in sector_lower or "margin" in sector_lower:
        return "CashPosition"
    elif "government" in sector_lower or "sovereign" in sector_lower or "treasury" in sector_lower or "state" in sector_lower:
        return "GovernmentSecurity"
    elif "debt" in sector_lower or "bond" in sector_lower or "debenture" in sector_lower or "commercial paper" in sector_lower:
        return "DebtInstrument"
    elif "etf" in sector_lower or "exchange traded fund" in sector_lower:
        return "ExchangeTradedFund"
    elif "money market" in sector_lower:
        return "MoneyMarketInstrument"
    else:
        return "EquityInstrument"

def load_jsons():
    raw_dir = BASE_DIR / "raw" / "factsheets"
    json_files = list(raw_dir.rglob("*.structured.json")) 
    data = []
    for j_path in json_files:
        with open(j_path, "r", encoding="utf-8") as f:
            data.extend(json.load(f))
    return data

def build_graph(data):
    print("Building Knowledge Graph...")
    G = nx.DiGraph()
    
    for fund_data in data:
        amc = fund_data["amc"]
        fund_name = fund_data["fund"]
        fund_id = f"{amc}|{fund_name}"
        
        raw_holdings = fund_data.get("holdings", [])
        holdings = [Holding(**h) if isinstance(h, dict) else h for h in raw_holdings]
        
        # Ensure AMC and Fund nodes exist
        G.add_node(amc, type="AMC", fibo_class="InvestmentManagementFirm")
        G.add_node(fund_id, type="Fund", name=fund_name, amc=amc, fibo_class="InvestmentFund")
        
        # AMC manages Fund
        G.add_edge(amc, fund_id, relation="manages")
        
        for holding in holdings:
            company = normalize(holding.company)
            sector = holding.sector
            pct = holding.percentage
            instrument_type = infer_instrument_type(sector)
            
            G.add_node(company, type="Company", original_name=holding.company, fibo_class="LegalEntity", fibo_instrument_class=instrument_type)
            G.add_node(sector, type="Sector", fibo_class="IndustrySector")
            
            # Fund holds Company
            G.add_edge(fund_id, company, relation="holds", percentage=pct)
            # Company in Sector
            G.add_edge(company, sector, relation="in_sector")
            
    return G

def save_graph(G, path):
    with open(path, "wb") as f:
        pickle.dump(G, f)

def load_graph(path):
    with open(path, "rb") as f:
        return pickle.load(f)

def query_1_who_holds_icici(G):
    print("\nQuery 1: Which funds hold ICICI Bank Ltd.?")
    funds = []
    target_company = resolve_company_name(G, "ICICI Bank Ltd.")
    if target_company in G:
        for u, v, data in G.in_edges(target_company, data=True):
            if data.get("relation") == "holds":
                funds.append((u, data["percentage"]))
                
    funds = sorted(funds, key=lambda x: x[1], reverse=True)[:10]
    for f, p in funds:
        print(f"  - {f} ({p}%)")
    return funds

def query_2_highest_exposure_banks(G):
    print("\nQuery 2: Which AMCs have the highest absolute exposure to 'Banks'?")
    amc_exposure = {}
    target_sector = "Banks"
    
    if target_sector in G:
        # Find all companies in Banks
        companies = [u for u, v, d in G.in_edges(target_sector, data=True) if d.get("relation") == "in_sector"]
        
        for company in companies:
            # Find all funds holding this company
            for fund, _, d in G.in_edges(company, data=True):
                if d.get("relation") == "holds":
                    pct = d["percentage"]
                    # Find AMC of this fund (fund is managed by AMC -> AMC is predecessor of Fund)
                    for amc in G.predecessors(fund):
                        if G.nodes[amc].get("fibo_class") == "InvestmentManagementFirm":
                            amc_exposure[amc] = amc_exposure.get(amc, 0) + pct
                            
    sorted_exposure = sorted(amc_exposure.items(), key=lambda x: x[1], reverse=True)
    for amc, exp in sorted_exposure:
        print(f"  - {amc}: {round(exp, 2)}")
    return sorted_exposure

def query_3_all_holdings_pharma(G):
    print("\nQuery 3: Show top 10 unique holdings in 'Pharmaceuticals & Biotechnology'")
    target_sector = "Pharmaceuticals & Biotechnology"
    companies = []
    if target_sector in G:
        companies = [u for u, v, d in G.in_edges(target_sector, data=True) if d.get("relation") == "in_sector"]
        
    for c in companies[:10]:
        safe_c = c.encode('ascii', 'replace').decode('ascii')
        print(f"  - {safe_c}")
    return companies

def query_4_fund_overlap(G):
    print("\nQuery 4: Find overlap between 'HDFC Flexi Cap Fund' and 'DSP Flexi Cap Fund'")
    fund1 = "HDFC|HDFC Flexi Cap Fund"
    fund2 = "DSP|DSP Flexi Cap Fund"
    
    holdings1 = set()
    if fund1 in G:
        holdings1 = {v for u, v, d in G.out_edges(fund1, data=True) if d.get("relation") == "holds"}
        
    holdings2 = set()
    if fund2 in G:
        holdings2 = {v for u, v, d in G.out_edges(fund2, data=True) if d.get("relation") == "holds"}
        
    overlap = holdings1.intersection(holdings2)
    print(f"  {len(overlap)} overlapping holdings found.")
    for h in list(overlap)[:5]:
        safe_h = h.encode('ascii', 'replace').decode('ascii')
        print(f"  - {safe_h}")
    return overlap

def sector_exposure(G, amc, sector):
    print(f"\nQuery 5: Sector exposure of '{amc}' to '{sector}'")
    total_exposure = 0.0
    if amc in G and sector in G:
        for fund in G.successors(amc):
            for comp, _, d in G.in_edges(sector, data=True):
                if d.get("relation") == "in_sector":
                    if G.has_edge(fund, comp):
                        total_exposure += G[fund][comp]["percentage"]
    print(f"  Total Exposure: {round(total_exposure, 2)}%")
    return total_exposure

def company_exposure(G, company):
    print(f"\nQuery 6: Which funds have the highest exposure to '{company}'?")
    exposure = []
    norm_company = resolve_company_name(G, company)
    if norm_company in G:
        for u, v, d in G.in_edges(norm_company, data=True):
            if d.get("relation") == "holds":
                exposure.append((u, d["percentage"]))
    exposure.sort(key=lambda x: x[1], reverse=True)
    for f, p in exposure[:5]:
        safe_f = f.encode('ascii', 'replace').decode('ascii')
        print(f"  - {safe_f}: {round(p, 2)}%")
    return exposure

def top_holdings(G, amc):
    print(f"\nQuery 7: Top overall holdings across AMC '{amc}'")
    holdings_agg = {}
    if amc in G:
        for fund in G.successors(amc):
            for u, v, d in G.out_edges(fund, data=True):
                if d.get("relation") == "holds":
                    holdings_agg[v] = holdings_agg.get(v, 0.0) + d["percentage"]
    sorted_agg = sorted(holdings_agg.items(), key=lambda x: x[1], reverse=True)
    for c, p in sorted_agg[:5]:
        safe_c = c.encode('ascii', 'replace').decode('ascii')
        print(f"  - {safe_c}: {round(p, 2)}")
    return sorted_agg

def fund_similarity(G, fund1, fund2):
    print(f"\nQuery 8: Similarity index between '{fund1}' and '{fund2}'")
    h1 = set()
    if fund1 in G:
        h1 = {v for u, v, d in G.out_edges(fund1, data=True) if d.get("relation") == "holds"}
    h2 = set()
    if fund2 in G:
        h2 = {v for u, v, d in G.out_edges(fund2, data=True) if d.get("relation") == "holds"}
        
    if not h1 or not h2:
        sim = 0.0
    else:
        sim = len(h1.intersection(h2)) / len(h1.union(h2))
    print(f"  Jaccard Similarity: {round(sim, 4)}")
    return sim
def funds_holding_both(G, company1, company2):
    c1 = resolve_company_name(G, company1)
    c2 = resolve_company_name(G, company2)
    f1 = set(u for u, v, d in G.in_edges(c1, data=True) if d.get("relation") == "holds")
    f2 = set(u for u, v, d in G.in_edges(c2, data=True) if d.get("relation") == "holds")
    return list(f1.intersection(f2))

def common_companies(G):
    total_amcs = len([n for n, d in G.nodes(data=True) if d.get("fibo_class") == "InvestmentManagementFirm"])
    common = []
    companies = [n for n, d in G.nodes(data=True) if d.get("fibo_class") == "LegalEntity"]
    for comp in companies:
        funds = set(u for u, v, d in G.in_edges(comp, data=True) if d.get("relation") == "holds")
        amcs = set(next(G.predecessors(f)) for f in funds)
        if len(amcs) == total_amcs and total_amcs > 0:
            common.append(comp)
    return common

def funds_in_multiple_sectors(G, sector1, sector2):
    f1 = set()
    if sector1 in G:
        companies1 = [u for u, v, d in G.in_edges(sector1, data=True) if d.get("relation") == "in_sector"]
        for c in companies1:
            f1.update(u for u, v, d in G.in_edges(c, data=True) if d.get("relation") == "holds")
    
    f2 = set()
    if sector2 in G:
        companies2 = [u for u, v, d in G.in_edges(sector2, data=True) if d.get("relation") == "in_sector"]
        for c in companies2:
            f2.update(u for u, v, d in G.in_edges(c, data=True) if d.get("relation") == "holds")
            
    return list(f1.intersection(f2))

def amc_diversification(G):
    div = []
    amcs = [n for n, d in G.nodes(data=True) if d.get("fibo_class") == "InvestmentManagementFirm"]
    for amc in amcs:
        sectors = set()
        for fund in G.successors(amc):
            for c, _, d in G.out_edges(fund, data=True):
                if d.get("relation") == "holds":
                    comp_sectors = [v for u, v, edge_d in G.out_edges(c, data=True) if edge_d.get("relation") == "in_sector"]
                    sectors.update(comp_sectors)
        div.append((amc, len(sectors)))
    return sorted(div, key=lambda x: x[1], reverse=True)

def company_popularity(G):
    pop = []
    companies = [n for n, d in G.nodes(data=True) if d.get("fibo_class") == "LegalEntity"]
    for comp in companies:
        funds = sum(1 for u, v, d in G.in_edges(comp, data=True) if d.get("relation") == "holds")
        pop.append((comp, funds))
    return sorted(pop, key=lambda x: x[1], reverse=True)

def sector_ranking(G):
    ranks = {}
    sectors = [n for n, d in G.nodes(data=True) if d.get("fibo_class") == "IndustrySector"]
    for sector in sectors:
        companies = [u for u, v, d in G.in_edges(sector, data=True) if d.get("relation") == "in_sector"]
        total = sum(d["percentage"] for c in companies for u, v, d in G.in_edges(c, data=True) if d.get("relation") == "holds")
        ranks[sector] = total
    return sorted(ranks.items(), key=lambda x: x[1], reverse=True)

def amc_comparison(G, amc1, amc2):
    def get_amc_companies(amc):
        companies = set()
        if amc in G:
            for fund in G.successors(amc):
                companies.update(v for u, v, d in G.out_edges(fund, data=True) if d.get("relation") == "holds")
        return companies
    c1 = get_amc_companies(amc1)
    c2 = get_amc_companies(amc2)
    if not c1 or not c2: return 0.0
    return len(c1.intersection(c2)) / len(c1.union(c2))

def find_similar_funds(G, target_fund):
    similarities = []
    funds = [n for n, d in G.nodes(data=True) if d.get("fibo_class") == "InvestmentFund" and n != target_fund]
    h1 = set(v for u, v, d in G.out_edges(target_fund, data=True) if d.get("relation") == "holds")
    if not h1: return []
    for fund in funds:
        h2 = set(v for u, v, d in G.out_edges(fund, data=True) if d.get("relation") == "holds")
        if h2:
            sim = len(h1.intersection(h2)) / len(h1.union(h2))
            similarities.append((fund, sim))
    return sorted(similarities, key=lambda x: x[1], reverse=True)[:5]

def main():
    graph_path = BASE_DIR / "graph.pkl"
    
    if graph_path.exists():
        print(f"Loading Knowledge Graph from {graph_path}...")
        G = load_graph(graph_path)
    else:
        print("Knowledge Graph not found. Initializing...")
        data = load_jsons()
        if not data:
            print("No data loaded. Please check raw factsheets path.")
        G = build_graph(data)
        save_graph(G, graph_path)
        print(f"Knowledge Graph saved to {graph_path}")
        
    print(f"\nGraph Built Successfully!")
    print(f"Total Nodes: {G.number_of_nodes()}")
    print(f"Total Edges: {G.number_of_edges()}")
    
    query_1_who_holds_icici(G)
    query_2_highest_exposure_banks(G)
    query_3_all_holdings_pharma(G)
    query_4_fund_overlap(G)
    
    sector_exposure(G, "HDFC", "Banks")
    company_exposure(G, "Infosys Limited")
    top_holdings(G, "Kotak")
    fund_similarity(G, "HDFC|HDFC Flexi Cap Fund", "DSP|DSP Flexi Cap Fund")

if __name__ == "__main__":
    main()
