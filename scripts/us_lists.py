"""Public US open-data lists for one state: Wikidata, Wikipedia, USGS place names, National Register, school locations, EPA brownfields.
Usage: us_lists.py <abbr> <State name> <south> <west> <north> <east> <outdir>. Every part may fail on its own."""
import csv, io, json, math, os, re, sys, time, urllib.parse, urllib.request, zipfile, traceback
AB, NAME, S, WE, N, EA, OUT = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7]), sys.argv[7]
os.makedirs(OUT, exist_ok=True); csv.field_size_limit(10**9)
def get(u, data=None, t=180, tries=4):
    for i in range(tries):
        try:
            r = urllib.request.Request(u, data=data, headers={"User-Agent": "vapormaps-import/1.0 (https://vapormaps.vercel.app)", "Accept": "*/*"})
            return urllib.request.urlopen(r, timeout=t).read()
        except Exception as e:
            print("retry", u[:120], e, flush=True); time.sleep(15 * (i + 1))
    raise RuntimeError("failed " + u[:120])
def save(k, v): json.dump(v, open(f"{OUT}/{AB.lower()}_{k}.json", "w"), ensure_ascii=False); print(k, len(v), flush=True)
def inbox(la, lo): return S <= la <= N and WE <= lo <= EA
def part(f):
    try: f()
    except Exception: print("PART FAILED", f.__name__); traceback.print_exc()

def wikidata():
    q = f"""SELECT ?i ?iLabel ?c (GROUP_CONCAT(DISTINCT ?tl;separator="; ") AS ?types) (GROUP_CONCAT(DISTINCT ?sl;separator="; ") AS ?state) (MAX(?cl) AS ?closed) (SAMPLE(?a) AS ?art) WHERE {{
 SERVICE wikibase:box {{ ?i wdt:P625 ?c . bd:serviceParam wikibase:cornerSouthWest "Point({WE} {S})"^^geo:wktLiteral . bd:serviceParam wikibase:cornerNorthEast "Point({EA} {N})"^^geo:wktLiteral . }}
 {{ ?i wdt:P5816 ?st }} UNION {{ ?i wdt:P3999 ?cl }} UNION {{ ?i wdt:P576 ?cl }} UNION {{ ?i wdt:P730 ?cl }} UNION {{ ?i wdt:P31/wdt:P279* wd:Q74047 }} UNION {{ ?i wdt:P31/wdt:P279* wd:Q109607 }}
 OPTIONAL {{ ?i wdt:P5816 ?s2 . ?s2 rdfs:label ?sl FILTER(lang(?sl)="en") }} OPTIONAL {{ ?i wdt:P31 ?t . ?t rdfs:label ?tl FILTER(lang(?tl)="en") }}
 OPTIONAL {{ ?a schema:about ?i ; schema:isPartOf <https://en.wikipedia.org/> }}
 SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en" }} }} GROUP BY ?i ?iLabel ?c"""
    d = json.loads(get("https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q)))
    o = []
    for b in d["results"]["bindings"]:
        m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", b["c"]["value"])
        if m: o.append({"q": b["i"]["value"].split("/")[-1], "n": b["iLabel"]["value"], "la": float(m[2]), "lo": float(m[1]), "types": b["types"]["value"], "state": b["state"]["value"], "closed": b.get("closed", {}).get("value", "")[:10], "art": b.get("art", {}).get("value", "")})
    save("wikidata", o)

API = "https://en.wikipedia.org/w/api.php?format=json&formatversion=2&"
NOW = re.compile(r"abandon|vacant|derelict|in ruins|\bruins\b|dilapidat|decay|disrepair|boarded|ghost town|closed|shuttered|unused|disused|crumbl|empty", re.I)
def wikipedia():
    la, lo = (S + N) / 2, (WE + EA) / 2; km = math.ceil(math.hypot((N - S) * 111 / 2, (EA - WE) * 111 * math.cos(math.radians(la)) / 2))
    pages = {}
    for w in ("abandoned", "vacant", "derelict", '"ghost town"', '"in ruins"', "ruins", "dilapidated", "shuttered", '"stands empty"', "disused", '"sits empty"', '"been closed since"', '"has been vacant"', '"was closed"', '"extinct town"', '"former hospital"', '"abandoned building"', "asylum", "sanatorium", '"dead mall"'):
        off = 0
        while off < 3000:
            q = urllib.parse.quote(f"nearcoord:{km}km,{la:.4f},{lo:.4f} {w}")
            d = json.loads(get(API + f"action=query&list=search&srnamespace=0&srlimit=500&srprop=&sroffset={off}&srsearch={q}"))
            r = d.get("query", {}).get("search", [])
            for x in r: pages.setdefault(x["pageid"], x["title"])
            if "continue" not in d: break
            off = d["continue"]["sroffset"]; time.sleep(1)
        print(w, len(pages), flush=True)
    ids = list(pages); o = []
    for i in range(0, len(ids), 50):
        d = json.loads(get(API + "action=query&prop=coordinates|revisions&coprimary=primary&colimit=max&rvslots=main&rvprop=content&pageids=" + "|".join(map(str, ids[i:i + 50]))))
        for p in d["query"]["pages"]:
            c = (p.get("coordinates") or [{}])[0]
            if "lat" not in c or not inbox(c["lat"], c["lon"]): continue
            t = p["revisions"][0]["slots"]["main"]["content"]; cats = re.findall(r"\[\[Category:([^\]|]+)", t)
            if NAME not in t: continue
            x = re.sub(r"<ref[^>/]*/>|<ref.*?</ref>|<!--.*?-->", "", t, flags=re.S)
            for _ in range(4): x = re.sub(r"\{\{[^{}]*\}\}", "", x)
            x = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", x).replace("'''", "").replace("''", ""); x = re.sub(r"\s+", " ", x)
            s = [y for y in re.split(r"(?<=[.!?]) ", x) if NOW.search(y)]
            o.append({"n": p["title"], "la": c["lat"], "lo": c["lon"], "cats": cats[:20], "len": len(x), "intro": x[:300], "hits": [y[:350] for y in s[:12]]})
        time.sleep(.5)
    save("wikipedia", o)

def gnis():
    z = zipfile.ZipFile(io.BytesIO(get(f"https://prd-tnm.s3.amazonaws.com/StagedProducts/GeographicNames/DomesticNames/DomesticNames_{AB}_Text.zip")))
    f = [x for x in z.namelist() if x.endswith(".txt")][0]; rd = csv.DictReader(io.TextIOWrapper(z.open(f), "utf-8-sig"), delimiter="|"); o = []
    for r in rd:
        n = r.get("feature_name", "")
        if "(historical)" in n.lower():
            try: o.append({"n": n, "c": r["feature_class"], "county": r.get("county_name"), "la": float(r["prim_lat_dec"]), "lo": float(r["prim_long_dec"])})
            except Exception: pass
    save("gnis", o)

def arc(base, where, fields="*", box=False):
    o, off = [], 0
    while True:
        p = {"where": where, "outFields": fields, "returnGeometry": "true", "outSR": 4326, "f": "json", "resultOffset": off, "resultRecordCount": 1000}
        if box: p.update(geometry=f"{WE},{S},{EA},{N}", geometryType="esriGeometryEnvelope", inSR=4326, spatialRel="esriSpatialRelIntersects")
        d = json.loads(get(base + "/query?" + urllib.parse.urlencode(p)))
        if "error" in d: raise RuntimeError(d["error"])
        fs = d.get("features", []); o += fs
        if not fs or not d.get("exceededTransferLimit"): return o
        off += len(fs)
def xy(g):
    if "x" in g: return g["y"], g["x"]
    p = [q for r in g.get("rings", []) for q in r]; return (sum(q[1] for q in p) / len(p), sum(q[0] for q in p) / len(p)) if p else (0, 0)
def nrhp():
    b = "https://mapservices.nps.gov/arcgis/rest/services/cultural_resources/nrhp_locations/MapServer"; o = []
    for l in json.loads(get(b + "?f=json"))["layers"]:
        if l.get("subLayerIds"): continue
        try: fs = arc(f"{b}/{l['id']}", "1=1", box=True)
        except Exception as e: print("layer", l["name"], e); continue
        for f in fs:
            a = f["attributes"]; la, lo = xy(f.get("geometry") or {}); o.append({"layer": l["name"], "n": a.get("RESNAME"), "city": a.get("City"), "st": a.get("State"), "ref": a.get("NRIS_Refnum"), "la": round(la, 6), "lo": round(lo, 6)})
    save("nrhp", o)
def acres():
    b = "https://geodata.epa.gov/arcgis/rest/services/OEI/FRS_INTERESTS/MapServer"
    L = json.loads(get(b + "?f=json"))["layers"]; print([(l["id"], l["name"]) for l in L]); o = []
    i = [l["id"] for l in L if "ACRES" in l["name"].upper()][0]
    for f in arc(f"{b}/{i}", f"STATE_CODE='{AB}'"):
        a = f["attributes"]; la, lo = xy(f.get("geometry") or {}); o.append({"n": a.get("PRIMARY_NAME"), "addr": a.get("LOCATION_ADDRESS"), "city": a.get("CITY_NAME"), "la": round(la, 6), "lo": round(lo, 6)})
    save("acres", o)
def schools():
    import openpyxl
    def load(y):
        z = zipfile.ZipFile(io.BytesIO(get(f"https://nces.ed.gov/programs/edge/data/EDGE_GEOCODE_PUBLICSCH_{y}.zip"))); print(y, z.namelist())
        x = [f for f in z.namelist() if f.lower().endswith(".xlsx")]; f = x[0] if x else [f for f in z.namelist() if f.lower().endswith((".txt", ".csv"))][0]
        if x:
            it = openpyxl.load_workbook(io.BytesIO(z.read(f)), read_only=True).active.iter_rows(values_only=True); h = [str(c).upper() for c in next(it)]; rows = (dict(zip(h, r)) for r in it)
        else: rows = csv.DictReader(io.TextIOWrapper(z.open(f), "latin-1"), delimiter="|")
        return [r for r in rows if r.get("STATE") == AB]
    new = load("2425"); pts = [(float(r["LAT"]), float(r["LON"])) for r in new]; ids = {str(r["NCESSCH"]) for r in new}; o = {}
    for y in ("1516", "1718", "1920", "2122"):
        try:
            for r in load(y):
                la, lo = float(r["LAT"]), float(r["LON"])
                if str(r["NCESSCH"]) in ids or any(abs(la - a) < .0025 and abs(lo - b) < .003 for a, b in pts): continue
                o[str(r["NCESSCH"])] = {"n": r["NAME"], "addr": r["STREET"], "city": r["CITY"], "la": la, "lo": lo, "last": y}
        except Exception as e: print("schools", y, e)
    save("schools", list(o.values()))
CAPI = "https://commons.wikimedia.org/w/api.php?format=json&formatversion=2&"
def commons():
    """Dated, geotagged photos on Wikimedia Commons whose title, text or category says abandoned / ruins / vacant."""
    la, lo = (S + N) / 2, (WE + EA) / 2; km = math.ceil(math.hypot((N - S) * 111 / 2, (EA - WE) * 111 * math.cos(math.radians(la)) / 2)); ids = {}
    for w in ("abandoned", "derelict", "ruins", "vacant", "dilapidated", '"ghost town"', '"boarded up"', "disused", "urbex", '"closed school"', '"former school"', '"former hospital"', '"dead mall"'):
        for q in (f"nearcoord:{km}km,{la:.4f},{lo:.4f} {w}", f'"{NAME}" {w}'):
            off = 0
            while off < 2000:
                d = json.loads(get(CAPI + f"action=query&list=search&srnamespace=6&srlimit=500&srprop=&sroffset={off}&srsearch=" + urllib.parse.quote(q)))
                for x in d.get("query", {}).get("search", []): ids.setdefault(x["pageid"], w)
                if "continue" not in d: break
                off = d["continue"]["sroffset"]; time.sleep(1)
    L = list(ids); o = []; print("commons files", len(L), flush=True)
    for i in range(0, len(L), 50):
        d = json.loads(get(CAPI + "action=query&prop=coordinates|categories|imageinfo&cllimit=max&clshow=!hidden&colimit=max&coprimary=primary&iiprop=extmetadata&iiextmetadatafilter=DateTimeOriginal|ImageDescription&pageids=" + "|".join(map(str, L[i:i + 50]))))
        for p in d["query"]["pages"]:
            c = (p.get("coordinates") or [{}])[0]; m = ((p.get("imageinfo") or [{}])[0].get("extmetadata") or {}); cats = [x["title"][9:] for x in p.get("categories", [])]
            if "lat" in c and not inbox(c["lat"], c["lon"]): continue
            de = re.sub(r"<[^>]+>|\s+", " ", m.get("ImageDescription", {}).get("value", ""))[:300]
            if "lat" not in c and NAME not in p["title"] + de + " ".join(cats): continue
            o.append({"n": p["title"][5:], "la": c.get("lat"), "lo": c.get("lon"), "date": re.sub(r"<[^>]+>", "", m.get("DateTimeOriginal", {}).get("value", ""))[:20], "desc": de, "cats": cats[:12], "w": ids[p["pageid"]]})
        time.sleep(.3)
    save("commons", o)
PARTS = os.environ.get("PARTS", "").split()
for f in (wikidata, gnis, nrhp, acres, schools, commons, wikipedia):
    if not PARTS or f.__name__ in PARTS: part(f)
