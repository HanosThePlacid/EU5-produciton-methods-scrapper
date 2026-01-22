import requests
import pandas as pd
from bs4 import BeautifulSoup

# 1) URL of Urban buildings page
url = "https://eu5.paradoxwikis.com/Urban_buildings"

# 2) Fetch HTML
resp = requests.get(url)
resp.raise_for_status()

# 3) Parse with BeautifulSoup
html = resp.text
soup = BeautifulSoup(html, "html.parser")

# 4) Storage for rows
rows = []

# 5) Loop through sections (h3 headers indicate categories)
for header in soup.select("h3"):
    category = header.get_text(strip=True)

    # iterate siblings until next h3
    sib = header.find_next_sibling()
    while sib and sib.name != "h3":
        # check for a wiki table element
        if sib.name == "table" and "wikitable" in sib.get("class", []):
            # skip header row and iterate table rows
            for tr in sib.find_all("tr")[1:]:
                cols = tr.find_all("td")
                if not cols:
                    continue

                # building name from first column
                building = cols[0].get_text(strip=True)

                # production methods are in last column (8th col index 7)
                prod_col = cols[-1]
                methods_ul = prod_col.find("ul")
                if not methods_ul:
                    # no production methods
                    rows.append({
                        "Category": category,
                        "Building": building,
                        "Method": "",
                        "Inputs": "",
                        "Outputs": ""
                    })
                    continue

                # loop each production method
                for method_li in methods_ul.find_all("li", recursive=False):
                    method_name = method_li.contents[0].strip()

                    inputs = []
                    outputs = []

                    # nested <ul> under this method contains Input/Output blocks
                    inner_ul = method_li.find("ul")
                    if inner_ul:
                        # iterate each list item
                        for part_li in inner_ul.find_all("li", recursive=False):
                            text = part_li.get_text(strip=True)

                            # Input block
                            if text.lower().startswith("input"):
                                goods_ul = part_li.find("ul")
                                if goods_ul:
                                    for g in goods_ul.find_all("li", recursive=False):
                                        a = g.find("a", title=True)
                                        amt_b = g.find("b")
                                        if a and amt_b:
                                            good_name = a["title"]
                                            amt = amt_b.get_text(strip=True)
                                            inputs.append(f"{good_name} {amt}")

                            # Output block
                            elif text.lower().startswith("output"):
                                goods_ul = part_li.find("ul")
                                if goods_ul:
                                    for g in goods_ul.find_all("li", recursive=False):
                                        a = g.find("a", title=True)
                                        amt_b = g.find("b")
                                        if a and amt_b:
                                            good_name = a["title"]
                                            amt = amt_b.get_text(strip=True)
                                            outputs.append(f"{good_name} {amt}")

                    rows.append({
                        "Category": category,
                        "Building": building,
                        "Method": method_name,
                        "Inputs": ", ".join(inputs),
                        "Outputs": ", ".join(outputs),
                    })
        sib = sib.find_next_sibling()

# 6) Create DataFrame
df = pd.DataFrame(rows)

# 7) Export to Excel
output_filename = "eu5_urban_buildings_production.xlsx"
df.to_excel(output_filename, index=False)

print("Saved Excel file:", output_filename)
