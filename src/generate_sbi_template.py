"""
SBI Factsheet Dataset Generator Template
========================================

Based on structure analysis of SBI factsheets:
1. No bullet points "•" in stock holdings.
2. Percentages are decimal-only numbers without "%" sign.
3. The percentage column immediately follows the company name (no industry column).
4. Spans wrap across lines.
"""

import fitz
import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding='utf-8')

# TODO: Update with target PDF name and corresponding TOC file
pdf_name = "SBI_001.pdf"
pdf_path = BASE_DIR / "raw" / "factsheets" / "sbi" / pdf_name
toc_path = BASE_DIR / "processed" / "sbi_001_toc.json"
output_path = BASE_DIR / "processed" / "spacy_training_sbi_001.json"

print("Template Script: This script is a placeholder and does not generate data.")
print("To implement actual extraction, complete the TODO sections below.")

# TODO: Implement line-merging to handle name wrap-around behavior.
# TODO: Use regex for matching company lines: r"^[A-Za-z0-9&().,'\- ]+(?:Ltd|Limited)$"
# TODO: Use decimal-only regex for percentages: r"^\d+\.\d+$"
# TODO: Look ahead immediately (next line or next line after wrap) to associate company with percentage.
# TODO: Ignore subsequent derivative and net asset columns if only raw holdings are desired.
# TODO: Use line_positions coordinate mapping to prevent overlapping spans.
