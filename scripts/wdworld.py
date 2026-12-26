"""Wikidata: places whose state of conservation is ruined / abandoned / derelict, and ghost towns, outside the US. Usage: wdworld.py <outdir>"""
import gzip, json, os, re, sys, time, urllib.parse, urllib.request
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def q(s):
    for i in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request("https://query.wikidata.org/sparql", urllib.parse.urlencode({"query": s, "format": "json"}).encode(), {"User-Agent": "vapormaps-import/1.0 (https://vapormaps.vercel.app)"}), timeout=120).read())["results"]["bindings"]
        except Exception as e: print("retry", str(e)[:100], flush=True); time.sleep(20 * (i + 1))
    return []
v = lambda b, k: b.get(k, {}).get("value", "")
st = q('SELECT ?s ?sLabel (COUNT(?i) AS ?n) WHERE { ?i wdt:P5816 ?s . SERVICE wikibase:label { bd:serviceParam wikibase:language "en" } } GROUP BY ?s ?sLabel ORDER BY DESC(?n) LIMIT 60')
for b in st: print("Q", v(b, "s").split("/")[-1], v(b, "sLabel"), v(b, "n"), flush=True)
W = re.compile(r"(?i)ruin|abandon|derelict|dilapid|disus|decay|vacant|poor|bad|crumbl|unused|neglect")
o = {}
def add(rows, how):
    for b in rows:
        m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", v(b, "c"))
        if not m or v(b, "cc") == "US": continue
        k = v(b, "i").split("/")[-1]; r = o.setdefault(k, {"q": k, "n": v(b, "l"), "la": round(float(m[2]), 5), "lo": round(float(m[1]), 5), "cc": v(b, "cc"), "t": [], "s": [], "w": v(b, "w"), "d": v(b, "d")[:160]})
        if v(b, "t") and v(b, "t") not in r["t"]: r["t"].append(v(b, "t"))
        if how not in r["s"]: r["s"].append(how)
T = """SELECT ?i ?c ?cc ?l ?t ?d (SAMPLE(?a) AS ?w) WHERE { %s ?i wdt:P625 ?c . OPTIONAL { ?i wdt:P17/wdt:P297 ?cc } OPTIONAL { ?i rdfs:label ?en FILTER(lang(?en)="en") } OPTIONAL { ?i rdfs:label ?m FILTER(lang(?m)="mul") } OPTIONAL { ?i wdt:P1448|wdt:P1705 ?nl } OPTIONAL { ?i rdfs:label ?ol FILTER(lang(?ol) IN ("de","fr","es","it","pl","nl","cs","pt","sv","nb","fi","ca","hu","ro","sk","sl","hr","lt","lv","et","da")) } BIND(COALESCE(?en,?m,?nl,?ol) AS ?l) FILTER(BOUND(?l)) OPTIONAL { ?i wdt:P31/rdfs:label ?t FILTER(lang(?t)="en") } OPTIONAL { ?i schema:description ?d FILTER(lang(?d)="en") } OPTIONAL { ?a schema:about ?i ; schema:isPartOf ?wp . FILTER(STRSTARTS(STR(?wp),"https://en.wikipedia")) } } GROUP BY ?i ?c ?cc ?l ?t ?d"""
for b in st:
    if W.search(v(b, "sLabel")): r = q(T % f"?i wdt:P5816 wd:{v(b, 's').split('/')[-1]} ."); add(r, v(b, "sLabel")); print(v(b, "sLabel"), "ids", len(r), len(o), flush=True); time.sleep(3)
for c, n in (("Q74047", "ghost town"), ("Q350895", "abandoned village"), ("Q15893266", "former entity")):
    if c == "Q15893266": continue
    r = q(T % f"?i wdt:P31 wd:{c} ."); add(r, n); print(n, "ids", len(r), len(o), flush=True); time.sleep(3)
with gzip.open(f"{OUT}/wdworld.json.gz", "wt") as h: json.dump(list(o.values()), h, ensure_ascii=False, separators=(",", ":"))
