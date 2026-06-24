import fitz
from predict_portfolio import is_portfolio_page, clean_portfolio_text

def dump():
    doc = fitz.open("../raw/factsheets/mirae/MIRAE_001.pdf")
    found = 0
    for i in range(len(doc)):
        text = doc[i].get_text("text")
        if is_portfolio_page(text):
            print(f"--- MIRAE PAGE {i+1} RAW ---")
            lines = text.splitlines()
            for line in lines[:50]:
                print(line.encode('ascii', 'replace').decode('ascii'))
                
            print("\n--- MIRAE PAGE {i+1} CLEANED ---")
            cleaned = clean_portfolio_text(text)
            for line in cleaned[:50]:
                print(line.encode('ascii', 'replace').decode('ascii'))
            
            found += 1
            if found >= 1:
                break

if __name__ == "__main__":
    dump()
