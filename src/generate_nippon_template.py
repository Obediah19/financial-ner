"""
Nippon Factsheet Dataset Generator Template
===========================================

Based on structure analysis of Nippon factsheets:
1. Company names end with standard suffixes and have trailing asterisks "*" for Top 10.
2. Percentages are decimal-only numbers without "%" sign.
3. The percentage column immediately follows the company name.
4. No split-company behavior (single line).
5. Industry headers and bottom table rows (e.g. "Cash", "Grand Total") must be ignored.
"""

import fitz
import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding='utf-8')

# TODO: Update with target PDF name and corresponding TOC file
pdf_name = "NIPPON_001.pdf"
pdf_path = BASE_DIR / "raw" / "factsheets" / "nippon" / pdf_name
toc_path = BASE_DIR / "processed" / "nippon_001_toc.json"
output_path = BASE_DIR / "processed" / "spacy_training_nippon_001.json"

print("Template Script: This script is a placeholder and does not generate data.")
print("To implement actual extraction, complete the TODO sections below.")

# TODO: Use regex for matching company lines ending in Ltd/Limited, supporting trailing asterisk:
#       r"^[A-Za-z0-9&().,'\- ]+(?:Ltd\.?|Limited)\*?$"
# TODO: Strip trailing asterisks "*" from extracted company names.
# TODO: Match decimal-only percentages in the next line: r"^\d+\.\d+$"
# TODO: Explicitly exclude headings (e.g. "Banks", "Auto Components") and bottom rows ("Equity Less Than 1%").
# TODO: Use line_positions coordinate mapping to prevent overlapping spans.
