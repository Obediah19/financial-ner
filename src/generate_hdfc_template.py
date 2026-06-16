"""
HDFC Factsheet Dataset Generator Template
=========================================

Based on structure analysis of HDFC factsheets:
1. Companies start with optional bullet "•" (Top 10 holdings) or leading spaces (others).
2. Percentages are decimal-only numbers without "%" sign.
3. Industry names appear between company names and percentages.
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
pdf_name = "HDFC_001.pdf"
pdf_path = BASE_DIR / "raw" / "factsheets" / "hdfc" / pdf_name
toc_path = BASE_DIR / "processed" / "hdfc_001_toc.json"
output_path = BASE_DIR / "processed" / "spacy_training_hdfc_001.json"

print("Template Script: This script is a placeholder and does not generate data.")
print("To implement actual extraction, complete the TODO sections below.")

# TODO: Implement line-merging to handle name wrap-around behavior
# TODO: Use regex for matching company lines:
#       - Must match both "• Company Name Ltd" and " Company Name Ltd"
# TODO: Use decimal-only regex for percentages: r"^\d+\.\d+$"
# TODO: Look ahead 2-4 lines skipping the industry name to associate company with percentage.
# TODO: Use line_positions coordinate mapping to prevent overlapping spans.
