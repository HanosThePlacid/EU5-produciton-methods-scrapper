import requests
from bs4 import BeautifulSoup

url = "https://eu5.paradoxwikis.com/Urban_buildings"
resp = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
resp.raise_for_status()
soup = BeautifulSoup(resp.text, "html.parser")

# Prefer CSS selector here: requires ALL classes
table = soup.find(
    "table",
    class_=["mildtable", "plainlist", "sortable", "jquery-tablesorter"]
)
if not table:
    raise RuntimeError("Table not found. Verify the page HTML or check if content is loaded via JS.")

# Rows (tbody might be missing)
rows = table.select("tbody tr") or table.select("tr")

# Quick sanity check: print first 2 rows as text
for r in rows[:2]:
    cells = r.find_all(["th", "td"])
    print([c.get_text(" ", strip=True) for c in cells])

# Extract table + collect titles inside each Production Method <li>
data = []
for r in rows:
    cols = r.find_all(["th", "td"])
    if not cols:
        continue

    row_text = [c.get_text(" ", strip=True) for c in cols]
    data.append(row_text)

    # Skip header rows that don't have enough columns
    if len(cols) < 8:
        continue

    # Production Methods column (based on your table layout)
    pm_col = cols[7]
    pm_root = pm_col.find("ul")
    if not pm_root:
        continue

    # Each top-level <li> is a production method
    for pm_li in pm_root.find_all("li", recursive=False):
        # Often the PM name is the first text node
        pm_name = None
        if pm_li.contents:
            pm_name = (pm_li.contents[0] or "").strip() or None

        # 1) title attribute directly on the <li> (if present)
        li_title = pm_li.get("title")  # None if not present

        # 2) any nested elements inside this <li> that have a title=""
        nested_titles = [
            t.get("title")
            for t in pm_li.select("[title]")
            if t.get("title")
        ]

        print("PM:", pm_name)
        print("  li_title:", li_title)
        print("  nested_titles:", nested_titles)

print("Extracted rows:", len(data))
