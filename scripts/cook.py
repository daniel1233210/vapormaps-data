"""Cook County assessor parcels (class, position) for the south suburbs, and Cook County municipal building footprints there. Usage: cook.py <outdir>"""
import gzip, json, os, sys, time, urllib.parse, urllib.request
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def get(u):
    for i in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "vapormaps-import/1.0"}), timeout=240).read())
        except Exception as e: print("retry", e, e.read()[:200] if hasattr(e, "read") else "", flush=True); time.sleep(8)
m = get("https://datacatalog.cookcountyil.gov/resource/nj4t-kc8j.json?" + urllib.parse.urlencode({"$select": "year,count(*)", "$group": "year", "$order": "year desc", "$limit": 4})); print(m, flush=True)
y = m[0]["year"]; o = []; off = 0
while True:
    d = get("https://datacatalog.cookcountyil.gov/resource/nj4t-kc8j.json?" + urllib.parse.urlencode({"$select": "pin,class,lat,lon", "$where": f"year='{y}' and lat between 41.46 and 41.65 and lon between -87.78 and -87.52", "$limit": 50000, "$offset": off, "$order": ":id"}))
    if not d: break
    o += d; off += 50000
    if len(d) < 50000: break
print(y, len(o), flush=True)
with gzip.open(OUT + "/cook_south.json.gz", "wt") as f: json.dump(o, f)
