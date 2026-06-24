import json
import networkx as nx
from pathlib import Path

def build_graph():
    print("Initializing Knowledge Graph...")
    G = nx.DiGraph()
    
    raw_dir = Path("../raw/factsheets")
    json_files = list(raw_dir.rglob("*.structured.json"))
    
    for j_path in json_files:
        with open(j_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        for fund_data in data:
            amc = fund_data["amc"]
            fund = fund_data["fund"]
            holdings = fund_data["holdings"]
            
            # Ensure AMC and Fund nodes exist
            G.add_node(amc, type="AMC")
            G.add_node(fund, type="Fund")
            
            # AMC manages Fund
            G.add_edge(amc, fund, relation="manages")
            # Fund belongs to AMC
            G.add_edge(fund, amc, relation="belongs_to")
            
            for holding in holdings:
                company = holding["company"]
                sector = holding["sector"]
                pct = holding["percentage"]
                
                G.add_node(company, type="Company")
                G.add_node(sector, type="Sector")
                
                # Fund holds Company
                G.add_edge(fund, company, relation="holds", percentage=pct)
                # Company in Sector
                G.add_edge(company, sector, relation="in_sector")
                
    return G

def query_1_who_holds_icici(G):
    print("\nQuery 1: Which funds hold ICICI Bank Ltd.?")
    funds = []
    target_company = "ICICI Bank Ltd."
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
                    # Find AMC of this fund
                    for amc in G.successors(fund):
                        if G.nodes[amc].get("type") == "AMC":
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
    fund1 = "HDFC Flexi Cap Fund"
    fund2 = "DSP Flexi Cap Fund"
    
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
    if company in G:
        for u, v, d in G.in_edges(company, data=True):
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

def main():
    G = build_graph()
    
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
    fund_similarity(G, "HDFC Flexi Cap Fund", "DSP Flexi Cap Fund")

if __name__ == "__main__":
    main()
