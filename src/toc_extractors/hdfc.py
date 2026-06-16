import re

def extract_hdfc(doc):

    funds = []

    for page_num in range(min(15, len(doc))):

        text = doc.load_page(page_num).get_text("text")

        if "CONTENTS" not in text.upper():
            continue

        lines = text.split("\n")

        i = 0

        while i < len(lines):

            line = lines[i].strip()

            if line.startswith("HDFC"):

                fund_name = re.sub(
                    r'\.+$',
                    '',
                    line
                ).strip()

                j = i + 1

                while j < len(lines):

                    next_line = lines[j].strip()

                    page_match = re.search(r"(\d+)(?:-\d+)?$", next_line)

                    if page_match:

                        funds.append({
                            "fund_name": fund_name,
                            "page": int(page_match.group(1))
                        })

                        i = j
                        break

                    elif next_line and not next_line.startswith("PAGE"):

                        next_line = re.sub(
                            r'\.+$',
                            '',
                            next_line
                        ).strip()

                        fund_name += " " + next_line

                    j += 1

            i += 1

        if funds:
            break

    return funds