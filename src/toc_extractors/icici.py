import re

def extract_icici(doc):

    funds = []

    text = doc.load_page(1).get_text("text")

    lines = text.split("\n")

    for i, line in enumerate(lines):

        line = line.strip()

        if line.startswith("ICICI Prudential"):

            fund_name = re.sub(r"\s+", " ", line)

            page_no = None

            for j in range(i + 1, min(i + 6, len(lines))):

                page_match = re.search(r"(\d+)(?:-\d+)?$", lines[j].strip())

                if page_match:

                    page_no = int(page_match.group(1))

                    break

            if page_no:

                objective = None

                for k in range(i + 1, min(i + 6, len(lines))):

                    candidate = re.sub(r"\s+", " ", lines[k]).strip()

                    if (
                        candidate
                        and (
                            candidate.startswith("An open")
                            or candidate.startswith("An Open")
                        )
                    ):

                        objective = candidate
                        break

                funds.append({

                    "fund_name": fund_name,

                    "page": page_no,

                    "investment_objective": objective

                })

    return funds