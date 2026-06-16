import re

def extract_nippon(doc):

    funds = []

    page = doc.load_page(1)

    text = page.get_text("text")

    lines = text.split("\n")

    for i in range(len(lines) - 1):

        current = lines[i].strip()

        next_line = lines[i + 1].strip()

        if current.startswith("Nippon India"):

            if re.fullmatch(r"\d+", next_line):

                funds.append({

                    "fund_name": current,

                    "page": int(next_line)

                })

    return funds