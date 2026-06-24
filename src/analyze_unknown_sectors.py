import json
from collections import Counter
from predict_portfolio import KNOWN_SECTORS, SECTOR_ALIASES

def main():
    known = {s.lower() for s in KNOWN_SECTORS} | {s.lower() for s in SECTOR_ALIASES.keys()} | {"unknown"}
    
    for amc in ["ICICI_001", "SBI_001", "NIPPON_001", "AXIS_001"]:
        try:
            with open(f"../raw/factsheets/{amc.split('_')[0].lower()}/{amc}.portfolio.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                
            unknowns = Counter()
            for h in data:
                sec = h["sector"].strip()
                if sec.lower() not in known:
                    unknowns[sec] += 1
                    
            print(f"\nTop 15 unrecognized sectors for {amc}:")
            for sec, count in unknowns.most_common(15):
                print(f"  {sec}: {count}")
        except Exception as e:
            print(f"Error reading {amc}: {e}")

if __name__ == "__main__":
    main()
