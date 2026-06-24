import subprocess
from pathlib import Path

def main():
    raw_dir = Path("../raw/factsheets")
    if not raw_dir.exists():
        print(f"Directory not found: {raw_dir}")
        return

    # Find all PDFs that end with _001.pdf
    pdfs = list(raw_dir.rglob("*_001.pdf"))
    
    if not pdfs:
        print("No *_001.pdf files found.")
        return

    print("Running batch test on found PDFs...\n")
    
    for pdf in pdfs:
        try:
            result = subprocess.run(
                ["py", "predict_portfolio.py", str(pdf)],
                capture_output=True,
                text=True,
                check=True
            )
            print(result.stdout.strip())
        except subprocess.CalledProcessError as e:
            print(f"Failed on {pdf.name}")
            print(e.stderr)

if __name__ == "__main__":
    main()
