import requests
from bs4 import BeautifulSoup

url = "https://eu5.paradoxwikis.com/Urban_buildings"
resp = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
resp.raise_for_status()
soup = BeautifulSoup(resp.text, "html.parser")

print(soup.title.get_text(strip=True) if soup.title else None)
print("tables:", len(soup.find_all("table")))
print("links:", len(soup.find_all("a")))



table = soup.select_one("table")          # refine selector later
rows = table.select("tr") if table else []
print("rows:", len(rows))
print(rows[0].get_text(" ", strip=True) if rows else None)




# 1) Get the table by class combo (CSS selector)
table = soup.select_one("table.mildtable.plainlist.sortable.jquery-tablesorter")
if not table:
    raise RuntimeError("Table not found. Check if the class names differ or if content is loaded dynamically.")

# 2) Get rows (handle missing <tbody>)
rows = table.select("tbody tr") or table.select("tr")
print("Row count:", len(rows))

# 3) Example: print first row cells as text (sanity check)
first = rows[0].find_all(["th", "td"]) if rows else []
print([c.get_text(" ", strip=True) for c in first])

# 4) Typical extraction into list-of-lists
data = []
for r in rows:
    cells = r.find_all(["th", "td"])
    if not cells:
        continue
    data.append([c.get_text(" ", strip=True) for c in cells])

# 'data' now contains the table as plain text rows
print("Extracted rows:", len(data))