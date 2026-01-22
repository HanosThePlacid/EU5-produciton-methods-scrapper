import requests
from bs4 import BeautifulSoup

url = "https://eu5.paradoxwikis.com/Urban_buildings"
resp = requests.get(url)
resp.raise_for_status()       # optional but recommended

html = resp.text              # here you set html
soup = BeautifulSoup(html, "html.parser")

rows = soup.select("table.mildtable tbody tr")

buildings = []

for row in rows:
    cols = row.find_all("td")
    if len(cols) < 8:
        continue

    # --- Building name ---
    name_div = cols[0].find("div", style=lambda x: x and "font-weight: bold" in x)
    building_name = name_div.get_text(strip=True) if name_div else None

    # --- Production Methods column ---
    pm_col = cols[7]
    pm_root = pm_col.find("ul")
    if not pm_root:
        continue

    production_methods = []

    for pm_li in pm_root.find_all("li", recursive=False):
        # get immediate text safely
        pm_name = pm_li.find(text=True, recursive=False)
        pm_name = pm_name.strip() if pm_name else ""

        inputs = []
        outputs = []

        inner_ul = pm_li.find("ul")
        if not inner_ul:
            continue

        li_items = inner_ul.find_all("li", recursive=False)

        mode = None
        for li in li_items:
            text = li.get_text(strip=True)

            if text.startswith("Input"):
                mode = "input"
                goods_ul = li.find("ul")
                if goods_ul:
                    for g in goods_ul.find_all("li", recursive=False):
                        a = g.find("a", title=True)
                        amount = g.find("b")
                        if a and amount:
                            inputs.append({
                                "good": a["title"],
                                "amount": float(amount.text)
                            })

            elif text.startswith("Output"):
                mode = "output"

            elif mode == "output":
                a = li.find("a", title=True)
                amount = li.find("b")
                if a and amount:
                    outputs.append({
                        "good": a["title"],
                        "amount": float(amount.text)
                    })

        production_methods.append({
            "method": pm_name,
            "inputs": inputs,
            "outputs": outputs
        })

    buildings.append({
        "building": building_name,
        "production_methods": production_methods
    })
