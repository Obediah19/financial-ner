import fitz

def dump_nippon():
    doc = fitz.open("../raw/factsheets/nippon/NIPPON_001.pdf")
    # find a page with portfolio
    for i in range(10, 20):
        text = doc[i].get_text("text")
        if "Portfolio" in text or "portfolio" in text:
            print(f"--- NIPPON PAGE {i} ---")
            lines = text.splitlines()
            for j in range(min(50, len(lines))):
                print(lines[j])
            break

if __name__ == "__main__":
    dump_nippon()
