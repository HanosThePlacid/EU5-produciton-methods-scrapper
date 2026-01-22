import requests
from bs4 import BeautifulSoup

url = "https://eu5.paradoxwikis.com/Urban_buildings"
resp = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
resp.raise_for_status()
soup = BeautifulSoup(resp.text, "html.parser")

# Match: <table class="mildtable plainlist sortable jquery-tablesorter" style ...>
table = soup.find(
    "table",
    class_=["mildtable", "plainlist", "sortable", "jquery-tablesorter"]
)
# If that doesn't work on this site, use the CSS selector instead:
# table = soup.select_one("table.mildtable.plainlist.sortable.jquery-tablesorter")

if not table:
    raise RuntimeError("Table not found. Verify the page HTML or check if content is loaded via JS.")

# Rows (tbody might be missing)
rows = table.select("tbody tr") or table.select("tr")

# Quick sanity check: print first 3 rows as text
for r in rows[:2]:
    cells = r.find_all(["th", "td"])
    print([c.get_text(" ", strip=True) for c in cells])

# Extract full table as list-of-lists
data = []
for r in rows:
    cells = r.find_all(["th", "td"])
    if not cells:
        continue
    data.append([c.get_text(" ", strip=True) for c in cells])

print("Extracted rows:", len(data))