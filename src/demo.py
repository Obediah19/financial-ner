import sys
from pathlib import Path
from factsheet_to_json import process_factsheet
from knowledge_graph import (
    sector_exposure, 
    company_exposure, 
    top_holdings, 
    fund_similarity, 
    query_1_who_holds_icici
)
import networkx as nx

def run_demo(pdf_path_str):
    pdf_path = Path(pdf_path_str)
    if not pdf_path.exists():
        print(f"Error: {pdf_path} not found.")
        return
        
    print(f"\n======================================")
    print(f" END-TO-END FACTSHEET INTELLIGENCE DEMO ")
    print(f"======================================\n")
    
    print(f"Step 1: Extracting Portfolio Data from {pdf_path.name}...")
    # Process PDF and extract holdings
    results = process_factsheet(pdf_path)
    if not results:
        print("No portfolio data found in this PDF.")
        return
        
    amc = results[0]["amc"]
    total_holdings = sum(len(f["holdings"]) for f in results)
    print(f"  [+] AMC Detected: {amc}")
    print(f"  [+] Funds Extracted: {len(results)}")
    print(f"  [+] Holdings Extracted: {total_holdings}")
    
    print(f"\nStep 2: Building Local Knowledge Graph...")
    G = nx.DiGraph()
    for fund_data in results:
        f_amc = fund_data["amc"]
        fund = fund_data["fund"]
        holdings = fund_data["holdings"]
        
        G.add_node(f_amc, type="AMC")
        G.add_node(fund, type="Fund")
        G.add_edge(f_amc, fund, relation="manages")
        G.add_edge(fund, f_amc, relation="belongs_to")
        
        for holding in holdings:
            company = holding["company"]
            sector = holding["sector"]
            pct = holding["percentage"]
            
            G.add_node(company, type="Company")
            G.add_node(sector, type="Sector")
            G.add_edge(fund, company, relation="holds", percentage=pct)
            G.add_edge(company, sector, relation="in_sector")
            
    print(f"  [+] Graph Nodes: {G.number_of_nodes()}")
    print(f"  [+] Graph Edges: {G.number_of_edges()}")
    
    print(f"\nStep 3: Running Managerial Reasoning Queries...")
    
    # Run a few dynamic queries based on extracted data
    first_fund = results[0]["fund"]
    second_fund = results[1]["fund"] if len(results) > 1 else first_fund
    first_holding = results[0]["holdings"][0]["company"]
    first_sector = results[0]["holdings"][0]["sector"]
    
    sector_exposure(G, amc, first_sector)
    company_exposure(G, first_holding)
    if first_fund != second_fund:
        fund_similarity(G, first_fund, second_fund)
        
    print(f"\n======================================")
    print(f" DEMO COMPLETE ")
    print(f"======================================\n")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: py demo.py <path_to_factsheet_pdf>")
        # Provide a default for easy testing if no args provided
        run_demo("../raw/factsheets/dsp/DSP_001.pdf")
    else:
        run_demo(sys.argv[1])
