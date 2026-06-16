import re

def extract_axis(doc):

    funds = []

    for page_num in range(1, 3):

        page = doc.load_page(page_num)

        text = page.get_text("text")

        lines = text.split("\n")

        i = 0

        while i < len(lines):

            line = lines[i].strip()

            clean_line = re.sub(r'[\.\u2026\u2022]', ' ', line)
            clean_line = re.sub(r'\s+', ' ', clean_line).strip()

            if clean_line.startswith("Axis"):

                # Case 1: Fund name and page number on same line
                match = re.search(
                    r'^(Axis\s+.*?)\s+(\d+)$',
                    clean_line
                )

                if match:

                    funds.append({
                        "fund_name": match.group(1).strip(),
                        "page": int(match.group(2))
                    })

                else:

                    # Case 2: Page number on following line(s)
                    page_digits = []

                    j = i + 1

                    while j < len(lines):

                        next_line = re.sub(
                            r'\s+',
                            '',
                            lines[j]
                        ).strip()

                        if next_line.isdigit():

                            page_digits.append(next_line)

                            j += 1

                        else:

                            break

                    if page_digits:

                        funds.append({
                            "fund_name": clean_line,
                            "page": int("".join(page_digits))
                        })

                        i = j - 1

            i += 1

    return funds