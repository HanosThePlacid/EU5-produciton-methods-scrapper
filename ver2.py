import re
import json
import requests
import pandas as pd
from bs4 import BeautifulSoup

URL = "https://eu5.paradoxwikis.com/Urban_buildings"

def parse_io(io_li):
    """
    Parse one <li> that represents either Input: ... or Output: ...
    Returns a dict: {good_name: amount, ...}
    """
    # Goods (icons/spans usually have title="Good Name")
    goods = [t.get("title") for t in io_li.select("[title]") if t.get("title")]

    # Amounts: extract numbers in visual order from the li text
    # (works for things like: "Input: 0.05 0.2" or "Output: 0.5")
    text = io_li.get_text(" ", strip=True)
    amounts = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)]

    # Pair by position (assumes wiki lists amounts in the same order as goods)
    out = {}
    for good, amt in zip(goods, amounts):
        out[good] = amt
    return out

def parse_pm(pm_li):
    """
    Parse one top-level production method <li>.
    Returns (pm_name, inputs_dict, outputs_dict)
    """
    # PM name is usually the first text node in the <li>
    pm_name = None
    if pm_li.contents:
        pm_name = (pm_li.contents[0] or "").strip() or None

    inputs = {}
    outputs = {}

    inner_ul = pm_li.find("ul")
    if inner_ul:
        # The inner <ul> typically has two <li> children: Input and Output
        for io_li in inner_ul.find_all("li", recursive=False):
            label = io_li.get_text(" ", strip=True).lower()
            if label.startswith("input"):
                inputs = parse_io(io_li)
            elif label.startswith("output"):
                outputs = parse_io(io_li)

    return pm_name, inputs, outputs

def main():
    resp = requests.get(URL, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Require ALL classes (most reliable)
    table = soup.find(
        "table",
        class_=["mildtable", "plainlist", "sortable", "jquery-tablesorter"]
    )
    if not table:
        raise RuntimeError("Table not found")

    rows = table.select("tbody tr") or table.select("tr")

    records = []

    for r in rows:
        cols = r.find_all("td")
        if len(cols) < 8:
            continue  # skip header / non-data rows

        # Building name (bold div in first column)
        name_div = cols[0].find("div", style=lambda s: s and "font-weight: bold" in s)
        building_name = name_div.get_text(strip=True) if name_div else cols[0].get_text(" ", strip=True)

        # Production methods column
        pm_col = cols[7]
        pm_root = pm_col.find("ul")
        if not pm_root:
            continue

        for pm_li in pm_root.find_all("li", recursive=False):
            pm_name, inputs, outputs = parse_pm(pm_li)

            # Store JSON strings (nice for Excel cells)
            records.append({
                "building_name": building_name,
                "production_method": pm_name,
                "inputs_json": json.dumps(inputs, ensure_ascii=False),
                "outputs_json": json.dumps(outputs, ensure_ascii=False),
                # also keep dicts if you want them in-memory:
                "inputs_dict": inputs,
                "outputs_dict": outputs,
            })

    df = pd.DataFrame.from_records(records, columns=[
        "building_name",
        "production_method",
        "inputs_json",
        "outputs_json",
        #"inputs_dict",
        #"outputs_dict",
    ])

    print(df.head(10).to_string(index=False))
    print("Rows:", len(df))

    # Optional: write to Excel
    # df[["building_name","production_method","inputs_json","outputs_json"]].to_excel("urban_buildings_pms.xlsx", index=False)

if __name__ == "__main__":
    main()
