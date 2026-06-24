import fitz

def dump_page_15():
    doc = fitz.open("../raw/factsheets/icici/ICICI_001.pdf")
    page = doc[14]
    print(page.get_text("text"))
    
if __name__ == "__main__":
    dump_page_15()
