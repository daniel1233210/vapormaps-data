"""Search ArcGIS Online and Socrata for public layers about vacant/abandoned buildings, and describe each layer. Usage: discover.py <outdir>"""
import json, sys, os, urllib.parse, urllib.request, time
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def get(u, t=40):
    for i in range(2):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "vapormaps-import/1.0"}), timeout=t).read())
        except Exception as e: err = str(e)[:80]; time.sleep(2)
    return {"err": err}
BOX = {"in": "-88.1,37.77,-84.78,41.77", "il": "-91.52,36.97,-87.0,42.51"}
WORDS = ["vacant abandoned", "vacant buildings", "vacant structures", "vacant houses", "vacant properties", "abandoned", "abandoned houses", "blight", "demolition", "unsafe buildings", "unsafe structures", "dilapidated", "condemned", "land bank", "code violations", "code enforcement", "housing condition", "parcel survey", "windshield survey", "brownfields", "boarded", "derelict", "foreclosure vacant", "tax sale", "surplus property", "vacant commercial", "vacant industrial"]
S = {}
for st, box in BOX.items():
    for w in WORDS:
        d = get("https://www.arcgis.com/sharing/rest/search?" + urllib.parse.urlencode({"q": f'({w}) AND (type:"Feature Service" OR type:"Map Service" OR type:"CSV" OR type:"Shapefile")', "bbox": box, "num": 100, "f": "json"}))
        for r in d.get("results", []):
            e = r.get("extent") or [[-180, -90], [180, 90]]
            if e and (e[1][0] - e[0][0] > 9 or e[1][1] - e[0][1] > 7): continue
            S.setdefault(r["id"], dict(st=st, title=r["title"], type=r["type"], url=r.get("url"), owner=r["owner"], mod=time.strftime("%Y-%m", time.gmtime(r["modified"] / 1000)), ext=[[round(c, 2) for c in p] for p in e], snip=(r.get("snippet") or "")[:140]))
print("items", len(S), flush=True)
for k, r in S.items():
    if r["url"] and "Service" in r["type"]:
        m = get(r["url"].rstrip("/") + "?f=json", 25); r["layers"] = []
        base = r["url"].rstrip("/")
        ls = m.get("layers") or ([m] if m.get("fields") else [])
        for l in ls[:12]:
            u = base if m.get("fields") else f"{base}/{l['id']}"
            c = get(u + "/query?where=1%3D1&returnCountOnly=true&f=json", 25).get("count"); f = m.get("fields") or get(u + "?f=json", 25).get("fields") or []
            r["layers"].append([u, l.get("name"), c, [x["name"] for x in f][:45]])
json.dump(S, open(OUT + "/discover.json", "w"), indent=0)
for host in ("www.indy.gov", "data.illinois.gov", "datacatalog.cookcountyil.gov", "data.cityofevanston.org"):
    d = get("https://api.us.socrata.com/api/catalog/v1?" + urllib.parse.urlencode({"domains": host, "q": "vacant", "limit": 20}))
    print(host, [(x["resource"]["name"], x["resource"]["id"]) for x in d.get("results", [])] or d.get("err"), flush=True)
import re
G = OUT + "/gary.zip"
for u in ("http://garycounts.org/img/Gary%20Parcel%20Survey%20data%20for%20download.zip", "https://web.archive.org/web/2023/http://garycounts.org/img/Gary%20Parcel%20Survey%20data%20for%20download.zip"):
    try:
        open(G, "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=200).read()); print("gary", u, os.path.getsize(G)); break
    except Exception as e: print("gary fail", u, e)
for t in ("Parcel_Boundaries_of_Indiana_Current", "Indiana parcels property class", "Indiana building footprints", "Lake County Indiana parcels", "Marion County parcels"):
    d = get("https://www.arcgis.com/sharing/rest/search?" + urllib.parse.urlencode({"q": t + ' type:"Feature Service"', "num": 12, "f": "json"}))
    for r in d.get("results", []): print("P", t, "|", r["title"], "|", r["owner"], "|", r.get("url"), flush=True)
