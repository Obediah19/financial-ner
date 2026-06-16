import re

def extract_sbi(doc):

    funds = []

    for page_num in [1, 2]:

        page = doc.load_page(page_num)

        blocks = page.get_text("dict")["blocks"]

        # 1. Gather all spans
        spans = []

        for b in blocks:

            if "lines" in b:

                for l in b["lines"]:

                    for s in l["spans"]:

                        spans.append(s)

        # 2. Group spans into lines based on y0 coordinates
        spans.sort(key=lambda s: s["bbox"][1])

        lines = []

        for s in spans:

            y0 = s["bbox"][1]

            text = s["text"].strip()

            if not text or text.startswith("."):
                continue

            found = False

            for line in lines:

                if abs(line["y0"] - y0) < 4.0:

                    line["spans"].append(s)

                    found = True

                    break

            if not found:

                lines.append({"y0": y0, "spans": [s]})

        # 3. Process each line to find fund names and page numbers
        fund_lines = []
        page_spans = []

        for line in lines:

            line["spans"].sort(key=lambda s: s["bbox"][0])

            line_spans = [s for s in line["spans"] if s["text"].strip()]

            if not line_spans:
                continue

            left_text = line_spans[0]["text"].strip()

            # Collect page number spans (x0 > 500 and is digit)
            for s in line_spans:

                t = s["text"].strip()

                if s["bbox"][0] > 500 and t.isdigit():

                    page_spans.append({
                        "y0": s["bbox"][1],
                        "page": int(t)
                    })

            # Check if it's a valid SBI fund line
            if left_text.startswith("SBI"):

                if "Funds Management" in left_text:
                    continue

                # Clean the fund name: remove (Previously known as...)
                name = left_text

                name = re.split(r"\s*\(\s*Previously", name, flags=re.IGNORECASE)[0]

                name = re.split(r"\s*Previously known", name, flags=re.IGNORECASE)[0]

                name = re.sub(r"\s+", " ", name).strip()

                fund_lines.append({
                    "y0": line["y0"],
                    "fund_name": name
                })

        # 4. Map each fund line to the closest page number span
        for fund in fund_lines:

            if not page_spans:
                continue

            closest_page = min(page_spans, key=lambda p: abs(p["y0"] - fund["y0"]))

            funds.append({
                "fund_name": fund["fund_name"],
                "page": closest_page["page"]
            })

    return funds