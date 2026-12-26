"""Raw copies of public ArcGIS layers (centre point + fields, no owner names). Usage: layers.py <outdir> <config.json in scripts/config>"""
import gzip, json, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); C = json.load(open("scripts/config/" + sys.argv[2]))
BAD = ("owner", "own_", "ownf", "owna", "ownc", "owns", "ownz", "taxbill", "mail", "deed", "note", "remark", "fileurl", "filename", "billing", "seller", "buyer", "shape", "globalid", "phone", "email", "editor", "creat", "applicant", "contact", "contractor", "collector", "printname", "ownrname", "cur_own", "pstl", "comment", "rps_", "cust", "firstname", "lastname", "first_name", "last_name", "taxpayer", "grantee", "c_o", "po_box", "path", "applic", "inspector", "ownname", "agent", "tenant", "occupant", "complain", "citedto", "violator", "defendant", "respons")
def get(u, data=None, t=120, n=4):
    for i in range(n):
        try:
            r = json.loads(urllib.request.urlopen(urllib.request.Request(u, data=urllib.parse.urlencode(data).encode() if data else None, headers={"User-Agent": "vapormaps-import/1.0"}), timeout=t).read())
            if "error" in r: raise Exception(str(r["error"])[:200])
            return r
        except Exception as e: err = str(e)[:200]; time.sleep(4 * (i + 1))
    print("  fail", u[-90:], err, flush=True); return {}
def cen(g):
    if not g: return None
    if "x" in g: return g["x"], g["y"], 0
    rs = g.get("rings")
    if not rs: return None
    r = max(rs, key=len); A = X = Y = 0; x0, y0 = r[0]
    for (a, b), (c, d) in zip(r, r[1:]):
        a, b, c, d = a - x0, b - y0, c - x0, d - y0; k = a * d - c * b; A += k; X += (a + c) * k; Y += (b + d) * k
    if abs(A) < 1e-16: return x0, y0, 0
    return x0 + X / (3 * A), y0 + Y / (3 * A), abs(A) / 2 * 111320 * 111320 * 0.755
def layer(c):
    n, u = c["name"], c["url"]; w = c.get("where", "1=1"); m = get(u + "?f=json")
    P = {"where": w, "returnIdsOnly": "true", "f": "json"}
    if c.get("box"): P.update({"geometry": c["box"], "geometryType": "esriGeometryEnvelope", "inSR": "4326", "spatialRel": "esriSpatialRelIntersects"})
    d = get(u + "/query", P); ids = sorted(d.get("objectIds") or []); oid = d.get("objectIdFieldName")
    if not ids: print("  no ids:", json.dumps(d)[:200], get(u + "/query", {"where": "1=1", "outFields": "*", "returnGeometry": "false", "resultRecordCount": 1, "f": "json"}).get("features", [None])[0], flush=True)
    F = [f["name"] for f in m.get("fields", []) if not any(k in f["name"].lower() for k in ("owner", "own_", "ownf", "owna", "ownc", "owns", "ownz", "taxbill", "mail", "deed", "note", "remark", "fileurl", "filename", "billing", "seller", "buyer", "shape", "globalid", "phone", "email", "editor", "creat", "collector", "printname", "ownrname", "cur_own", "pstl", "comment", "rps_", "cust", "firstname", "lastname", "first_name", "last_name", "taxpayer", "grantee", "c_o", "po_box", "path", "applic", "inspector", "ownname", "agent", "tenant", "occupant", "complain", "citedto", "violator", "defendant", "respons"))]
    if not c.get("fields"): print("ERROR", n, 'not copied: add "fields" with only the columns you need (never people or owners). Columns:', [f["name"] for f in m.get("fields", [])], flush=True); return
    F = c["fields"]; k = min(c.get("page", 500), m.get("maxRecordCount") or 1000)
    if c.get("geom") is False: g = {"returnGeometry": "false"}
    else: g = {"returnGeometry": "true", "outSR": "4326", "geometryPrecision": "6"}
    def page(b):
        r = get(u + "/query", {"objectIds": ",".join(map(str, b)), "outFields": ",".join(F), "f": "json", **g}); o = []
        for f in r.get("features", []):
            p = cen(f.get("geometry")); a = {x: v for x, v in f["attributes"].items() if v not in (None, "", " ")}
            if p: a["_lo"], a["_la"], a["_m2"] = round(p[0], 6), round(p[1], 6), round(p[2])
            if c.get("rings") and (f.get("geometry") or {}).get("rings"): a["_r"] = [[round(q[0], 6), round(q[1], 6)] for q in max(f["geometry"]["rings"], key=len)]
            o.append(a)
        return o
    with ThreadPoolExecutor(6) as ex: rows = [x for p in ex.map(page, [ids[i:i + k] for i in range(0, len(ids), k)]) for x in p]
    fn = f"{OUT}/lay_{n}.json.gz"
    with gzip.open(fn, "wt") as f: json.dump(rows, f)
    print(n, "ids", len(ids), "rows", len(rows), os.path.getsize(fn) // 1000, "kB", json.dumps(rows[0])[:330] if rows else m.get("error"), flush=True)
for u in C.get("describe", []):
    m = get(u + "?f=json", n=2)
    if m.get("layers"):
        for l in m["layers"]: print("D", u[-70:], l["id"], l["name"], flush=True)
    if m.get("fields"): print("D", u[-70:], m.get("name"), get(u + "/query?where=1%3D1&returnCountOnly=true&f=json", n=2).get("count"), [f["name"] for f in m["fields"]], flush=True)
def app(i, d=0):
    x = get(f"https://www.arcgis.com/sharing/rest/content/items/{i}/data?f=json", n=2); t = json.dumps(x); import re
    for l in x.get("operationalLayers", []): print("D", i[:8], l.get("title"), l.get("url"), l.get("itemId"), flush=True)
    if d < 2:
        for j in sorted(set(re.findall(r'(?i)"(?:webmap|itemId|mapItemId|portalItemId)": ?"([0-9a-f]{32})"', t)))[:8]: app(j, d + 1)
    print("D", i[:8], "urls", sorted(set(re.findall(r'https://[^"\\ ]+/(?:Feature|Map)Server(?:/\d+)?', t)))[:20], flush=True)
for i in C.get("apps", []): app(i)
for u, f, *wh in C.get("distinct", []):
    r = get(u + "/query?" + urllib.parse.urlencode({"where": (wh or ["1=1"])[0], "groupByFieldsForStatistics": f, "outStatistics": json.dumps([{"statisticType": "count", "onStatisticField": f, "outStatisticFieldName": "n"}]), "f": "json"}), n=2)
    print("V", f, sorted([[x["attributes"].get("n") or x["attributes"].get("N"), x["attributes"].get(f)] for x in r.get("features", [])], key=lambda t: -(t[0] or 0))[:60], flush=True)
for h, i, p in C.get("soda_show", []):
    print("Q", i, json.dumps(get(f"https://{h}/resource/{i}.json?" + urllib.parse.urlencode({"$" + k: v for k, v in p.items()})))[:3500], flush=True)
for h, i, n, p in C.get("soda", []):
    o, off = [], 0
    while True:
        d = get(f"https://{h}/resource/{i}.json?" + urllib.parse.urlencode({**{"$" + k: v for k, v in p.items()}, "$limit": 50000, "$offset": off, "$order": ":id"}))
        if not isinstance(d, list): break
        o += [{k: v for k, v in r.items() if not any(b in k.lower() for b in BAD + ("inspector", "licno"))} for r in d]; off += 50000
        if len(d) < 50000: break
    with gzip.open(f"{OUT}/lay_{n}.json.gz", "wt") as f: json.dump(o, f)
    print(n, "ids", len(o), "rows", len(o), flush=True)
for n, u, F, keep in C.get("csv", []):  # public CSV files; owner fields always dropped; keep = {field: regex}
    try:
        import csv, io, re
        t = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "vapormaps-import/1.0"}), timeout=300).read().decode("utf-8-sig", "replace")
        rd = csv.DictReader(io.StringIO(t)); H = rd.fieldnames; print("D", n, H, flush=True)
        F = [f for f in (F or H) if not any(k in f.lower() for k in BAD)]
        o = [{f: r[f] for f in F if r.get(f)} for r in rd if all(re.search(x, r.get(f) or "") for f, x in (keep or {}).items())]
        with gzip.open(f"{OUT}/lay_{n}.json.gz", "wt") as f: json.dump(o, f)
        print(n, "ids", len(o), json.dumps(o[:2])[:600], flush=True)
    except Exception as e: print(n, "ERROR", repr(e)[:200], flush=True)
for n, page, rx, keep in C.get("sheet", []):  # spreadsheet linked from a public web page; only the columns matching keep are saved
    try:
        import io, re, subprocess
        subprocess.run([sys.executable, "-m", "pip", "-q", "install", "--break-system-packages", "openpyxl", "xlrd", "pandas"]); import importlib, site; importlib.invalidate_caches(); sys.path += [site.getusersitepackages()]; import pandas as pd
        H = {"User-Agent": "Mozilla/5.0 (vapormaps-import)"}; h = urllib.request.urlopen(urllib.request.Request(page, headers=H), timeout=90).read().decode("utf-8", "replace")
        L = [(u, re.sub("<.*?>", "", t).strip()) for u, t in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', h, re.S) if re.search(rx, u + " " + t)]; print("D", n, "links", L[:8], flush=True)
        r = urllib.request.urlopen(urllib.request.Request(urllib.parse.urljoin(page, L[0][0].replace("&amp;", "&")), headers=H), timeout=120); b = r.read(); print("D", n, r.headers.get("Content-Type"), len(b), r.headers.get("Last-Modified"), r.headers.get("Content-Disposition"), flush=True)
        df = pd.read_excel(io.BytesIO(b), header=None, dtype=str); i = next((k for k in range(min(12, len(df))) if df.iloc[k].notna().sum() >= 3), 0); df.columns = [str(c).strip() for c in df.iloc[i]]; df = df.iloc[i + 1:]; print("D", n, "columns", list(df.columns), len(df), flush=True)
        F = [c for c in df.columns if re.search(keep, c) and not any(k in c.lower() for k in BAD)]; o = [{c: v for c, v in zip(F, r) if isinstance(v, str)} for r in df[F].values.tolist()]
        with gzip.open(f"{OUT}/lay_{n}.json.gz", "wt") as f: json.dump(o, f)
        print(n, "ids", len(o), json.dumps(o[:3]), flush=True)
    except Exception as e: print(n, "ERROR", repr(e)[:300], flush=True)
for n, p in C.get("batch", []):  # Census batch geocoder; file lines: id,street,city,state,zip
    import csv, io
    T = open("scripts/config/" + p).read().strip().split("\n"); o = []
    for i in range(0, len(T), 1500):
        B = "vapormapsbatch"; b = "".join(f'--{B}\r\nContent-Disposition: form-data; name="{k}"{x}\r\n\r\n{v}\r\n' for k, x, v in (("benchmark", "", "Public_AR_Current"), ("addressFile", '; filename="a.csv"\r\nContent-Type: text/csv', "\n".join(T[i:i + 1500])))) + f"--{B}--\r\n"
        for a in range(4):
            try:
                t = urllib.request.urlopen(urllib.request.Request("https://geocoding.geo.census.gov/geocoder/locations/addressbatch", b.encode(), {"Content-Type": "multipart/form-data; boundary=" + B, "User-Agent": "vapormaps-import/1.0"}), timeout=600).read().decode("utf-8", "replace"); break
            except Exception as e: print("  fail batch", repr(e)[:150], flush=True); t = ""; time.sleep(20)
        for r in csv.reader(io.StringIO(t)):
            if len(r) > 5 and r[2] == "Match": x, y = r[5].split(","); o.append({"id": r[0], "q": r[1], "m": r[4], "x": r[3], "_la": float(y), "_lo": float(x)})
    with gzip.open(f"{OUT}/lay_{n}.json.gz", "wt") as f: json.dump(o, f)
    print(n, "ids", len(o), "of", len(T), json.dumps(o[:2]), flush=True)
for q in C.get("search", []):
    d = get("https://www.arcgis.com/sharing/rest/search?" + urllib.parse.urlencode({"q": q, "num": 60, "f": "json", "sortField": "modified", "sortOrder": "desc"}))
    for r in d.get("results", []):
        print("S", q[:34], "|", r["title"][:70], "|", r["owner"][:25], time.strftime("%Y-%m", time.gmtime(r["modified"] / 1000)), "|", r.get("url"), "|", [round(v, 1) for v in (r.get("extent") or [[0, 0]])[0]], flush=True)
for c in C.get("layers", []):
    try: layer(c)
    except Exception as e: print(c["name"], "ERROR", repr(e)[:200], flush=True)

for f in C.get("tiger", []):  # US Census street address ranges for one county (5-digit code), so addresses can be looked up offline
    import io, zipfile, subprocess; subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--target", "/tmp/pyl", "pyshp"], check=False); sys.path.insert(0, "/tmp/pyl"); import shapefile
    for y in ("2025", "2024"):
        try: b = urllib.request.urlopen(urllib.request.Request(f"https://www2.census.gov/geo/tiger/TIGER{y}/ADDRFEAT/tl_{y}_{f}_addrfeat.zip", headers={"User-Agent": "vapormaps-import/1.0"}), timeout=300).read(); break
        except Exception as e: print("  fail tiger", f, y, repr(e)[:120], flush=True); b = b""
    if not b: continue
    z = zipfile.ZipFile(io.BytesIO(b)); g = {k: io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith("." + k)))) for k in ("shp", "shx", "dbf")}; o = []
    for sr in shapefile.Reader(**g).iterShapeRecords():
        r = sr.record.as_dict(); P = sr.shape.points
        if len(P) > 6: P = P[::max(1, len(P) // 5)] + [P[-1]]
        o.append([r["FULLNAME"]] + [r.get(k) or "" for k in ("LFROMHN", "LTOHN", "RFROMHN", "RTOHN", "ZIPL", "ZIPR")] + [[[round(a, 5), round(c, 5)] for a, c in P]])
    with gzip.open(f"{OUT}/tig_{f}.json.gz", "wt") as h: json.dump(o, h, separators=(",", ":"))
    print("tiger", f, len(o), flush=True)

if C.get("geonames"):  # places over 500 people (GeoNames, CC BY): name, region, country code, lat, lon, population
    import io, zipfile; g = lambda u: urllib.request.urlopen(urllib.request.Request("https://download.geonames.org/export/dump/" + u, headers={"User-Agent": "vapormaps-import/1.0"}), timeout=300).read()
    A = {r[0]: r[1] for r in (l.split("\t") for l in g("admin1CodesASCII.txt").decode().split("\n")) if len(r) > 1}; o = []
    for l in zipfile.ZipFile(io.BytesIO(g("cities500.zip"))).read("cities500.txt").decode().split("\n"):
        r = l.split("\t")
        if len(r) > 14 and r[8] != "US": o.append([r[1], A.get(r[8] + "." + r[10], ""), r[8], round(float(r[4]), 4), round(float(r[5]), 4), int(r[14] or 0)])
    with gzip.open(f"{OUT}/geonames.json.gz", "wt") as h: json.dump(o, h, ensure_ascii=False, separators=(",", ":"))
    print("geonames ids", len(o), flush=True)
