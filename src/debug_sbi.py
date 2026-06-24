import fitz

def dump_sbi():
    doc = fitz.open("../raw/factsheets/sbi/SBI_001.pdf")
    for i in range(20, 50):
        text = doc[i].get_text("text")
        if "Company" in text and ("Industry" in text or "Sector" in text) and "%" in text:
            print(f"--- SBI PAGE {i} ---")
            lines = text.splitlines()
            for j in range(min(100, len(lines))):
                safe_line = lines[j].encode('ascii', 'replace').decode('ascii')
                print(safe_line)
            break

if __name__ == "__main__":
    dump_sbi()
