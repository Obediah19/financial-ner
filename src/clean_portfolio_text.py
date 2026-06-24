import sys
import re
from pathlib import Path

def clean_text_file(input_path, output_path):
    with open(input_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    out_lines = []
    
    # State flags
    skip_footer = False
    skip_stats_block = False

    # Keywords to trigger skipping
    remove_keywords = [
        "PERFORMANCE",
        "STATISTICAL MEASURES",
        "AUM",
        "ASSETS UNDER MANAGEMENT",
        "EXIT LOAD",
        "BENCHMARK",
        "FUND MANAGER",
        "DATE OF ALLOTMENT",
        "INCEPTION DATE"
    ]

    for line in lines:
        line_clean = line.strip()
        upper_line = line_clean.upper()

        # 1. Check if we are starting a new page/fund
        if "--- PAGE" in upper_line:
            skip_footer = False
            skip_stats_block = False
            out_lines.append(line)
            continue

        # 2. Check if we hit "Grand Total" or "100.00%"
        # The user wants to remove everything after this for each fund.
        if "GRAND TOTAL" in upper_line or "100.00%" in upper_line or upper_line == "100.00":
            skip_footer = True
            continue

        if skip_footer:
            continue

        # 3. Resume keeping lines when we hit the PORTFOLIO section
        if upper_line == "PORTFOLIO":
            skip_stats_block = False
            out_lines.append(line)
            continue

        # 4. Check for keywords to remove
        if any(kw in upper_line for kw in remove_keywords):
            # When we hit a stat like FUND MANAGER, we can start skipping 
            # until the actual PORTFOLIO section begins.
            skip_stats_block = True
            continue

        if skip_stats_block:
            continue

        # Otherwise, keep the line
        # We also ignore empty lines to make it cleaner
        if line_clean:
            out_lines.append(line)

    with open(output_path, "w", encoding="utf-8") as f:
        f.writelines(out_lines)

def main():
    if len(sys.argv) < 2:
        print("Usage: py clean_portfolio_text.py <input_file.txt>")
        return

    input_path = Path(sys.argv[1])
    if not input_path.exists():
        print(f"File not found: {input_path}")
        return

    output_path = input_path.with_suffix(".cleaned.txt")
    print(f"Cleaning {input_path} ...")
    
    clean_text_file(input_path, output_path)
    
    print(f"Saved cleaned text to: {output_path}")

if __name__ == "__main__":
    main()
