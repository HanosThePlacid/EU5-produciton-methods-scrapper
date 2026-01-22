import re
import json
import requests
import pandas as pd
from bs4 import BeautifulSoup

URL = "https://eu5.paradoxwikis.com/Urban_buildings"

def extract_goods_titles(elem):
    """
    Collect good names from title= and (fallback) img alt= within elem.
    Returns a list in DOM order, de-duplicated while preserving order.
    """
    goods = []
    seen = set()

    # Most common: title="Good Name" on <a>, <span>, <img>, etc.
    for t in elem.select("[title]"):
        v = t.get("title")
        if v and v not in seen:
            seen.add(v)
            goods.append(v)

    # Fallback: some wikis use img alt="Good Name" without title
    for img in elem.find_all("img", alt=True):
        v = img.get("alt")
        if v and v not in seen:
            seen.add(v)
            goods.append(v)

    return goods

def extract_amounts(elem):
    text = elem.get_text(" ", strip=True)
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)]

def parse_io(io_li, pm_li=None, input_goods_already=None, is_output=False):
    """
    Parse one Input/Output <li> into {good: amount}.
    For Output, if goods are missing in the Output <li>, fallback to pm_li titles minus input goods.
    """
    goods = extract_goods_titles(io_li)
    amounts = extract_amounts(io_li)

    # Fallback specifically for Output rows on this page
    if is_output and (not goods) and pm_li is not None:
        pm_goods = extract_goods_titles(pm_li)
        input_set = set(input_goods_already or [])
        goods = [g for g in pm_goods if g not in input_set]

    out = {}
    for good, amt in zip(goods, amounts):
        out[good] = amt
    return out

def is_input_li(io_li):
    label = io_li.get_text(" ", strip=True).lower()
    return re.match(r"^\s*input\b", label) is not None

def is_output_li(io_li):
    label = io_li.get_text(" ", strip=True).lower()
    return re.match(r"^\s*output\b", label) is not None

def parse_pm(pm_li):
    """
    Parse one top-level production method <li>.
    Returns (pm_name, inputs_dict, outputs_dict)
    """
    pm_name = None
    if pm_li.contents:
        pm_name = (pm_li.contents[0] or "").strip() or None

    inputs = {}
    outputs = {}

    inner_ul = pm_li.find("ul")
    if inner_ul:
        # First pass: inputs
        for io_li in inner_ul.find_all("li", recursive=False):
            if is_input_li(io_li):
                inputs = parse_io(io_li)

        # Second pass: outputs (can depend on input goods)
        input_goods = list(inputs.keys())
        for io_li in inner_ul.find_all("li", recursive=False):
            if is_output_li(io_li):
                outputs = parse_io(
                    io_li,
                    pm_li=pm_li,
                    input_goods_already=input_goods,
                    is_output=True
                )

    return pm_name, inputs, outputs

def main():
    resp = requests.get(URL, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Your current method (matches ANY of those classes). Works here, but is not "all classes".
    table = soup.find("table", class_=["mildtable", "plainlist", "sortable", "jquery-tablesorter"])
    if not table:
        raise RuntimeError("Table not found")

    rows = table.select("tbody tr") or table.select("tr")

    records = []

    for r in rows:
        cols = r.find_all("td")
        if len(cols) < 8:
            continue

        name_div = cols[0].find("div", style=lambda s: s and "font-weight: bold" in s)
        building_name = name_div.get_text(strip=True) if name_div else cols[0].get_text(" ", strip=True)

        pm_col = cols[7]
        pm_root = pm_col.find("ul")
        if not pm_root:
            continue

        for pm_li in pm_root.find_all("li", recursive=False):
            pm_name, inputs, outputs = parse_pm(pm_li)

            records.append({
                "building_name": building_name,
                "production_method": pm_name,
                "inputs_json": json.dumps(inputs, ensure_ascii=False),
                "outputs_json": json.dumps(outputs, ensure_ascii=False),
            })

    df = pd.DataFrame.from_records(records, columns=[
        "building_name",
        "production_method",
        "inputs_json",
        "outputs_json",
    ])

    print(df.head(15).to_string(index=False))
    print("Rows:", len(df))

    # df.to_excel("urban_buildings_pms.xlsx", index=False)

if __name__ == "__main__":
    main()
