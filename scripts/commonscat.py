"""Wikimedia Commons category trees about abandoned buildings and ghost towns: every category with its coordinates and the coordinates and dates of its photos (no pictures are copied).
Usage: commonscat.py <outdir> <config {"cc": {"us": ["Category:Abandoned buildings in the United States"]}, "minutes": 120}>"""
import gzip, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); C = json.load(open("scripts/config/" + sys.argv[2])); API = "https://commons.wikimedia.org/w/api.php?format=json&formatversion=2&maxlag=5&"; T0 = time.time(); LIM = C.get("minutes", 120) * 60; nreq = 0
def get(q):
    global nreq
    for i in range(7):
        nreq += 1; time.sleep(.25)
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(API + q, headers={"User-Agent": "vapormaps-import/1.0 (https://vapormaps.vercel.app)"}), timeout=90).read())
            if d.get("error", {}).get("code") == "maxlag": time.sleep(6); continue
            return d
        except urllib.error.HTTPError as e: w = int(e.headers.get("Retry-After") or 0) if str(e.headers.get("Retry-After") or "").isdigit() else 0; time.sleep(max(w, 8 * (i + 1)))
        except Exception: time.sleep(8 * (i + 1))
    return {}
BADC = re.compile(r"(?i)\bfilms?\b|interiors? of|\bby (?:photographer|year|date|month)|people|\bdemolished|video|\bmaps?\b|plans? of|cemeter|animals|vehicles|automobiles|ships|aircraft|trains|locomotives|railway lines|rail lines|roads|bridges|canals|archaeolog|castles? ruins|ancient|roman |medieval|prehistoric|books|logos|graffiti|details of|by night|aerial|panoram|18\d\d|19[0-7]\d")
def one(cc, roots):
    seen, q, o = set(), [(r, 0, "") for r in roots], []
    while q:
        if time.time() - T0 > LIM: print(cc, "STOPPED at time limit, left", len(q), flush=True); break
        B, q = q[:40], q[40:]; B = [b for b in B if b[0] not in seen]; seen |= {b[0] for b in B}
        if not B: continue
        co = {}
        d = get("action=query&prop=coordinates|categoryinfo&coprimary=primary&colimit=max&titles=" + urllib.parse.quote("|".join(b[0] for b in B)))
        for p in d.get("query", {}).get("pages", []): co[p["title"]] = ((p.get("coordinates") or [{}])[0], p.get("categoryinfo") or {})
        for t, dep, par in B:
            c, ci = co.get(t, ({}, {})); r = {"n": t[9:], "p": par, "d": dep, "f": ci.get("files", 0), "s": ci.get("subcats", 0)}
            if "lat" in c: r["la"], r["lo"] = round(c["lat"], 5), round(c["lon"], 5)
            if ci.get("subcats") and dep < 7 and not ("lat" in c and dep > 1):
                cont = ""
                while True:
                    d = get("action=query&list=categorymembers&cmtype=subcat&cmlimit=500&cmtitle=" + urllib.parse.quote(t) + cont)
                    for m in d.get("query", {}).get("categorymembers", []):
                        if m["title"] not in seen and not BADC.search(m["title"]): q.append((m["title"], dep + 1, t[9:]))
                    if "continue" not in d: break
                    cont = "&cmcontinue=" + urllib.parse.quote(d["continue"]["cmcontinue"])
            if ci.get("files"):
                cont, F = "", []
                for _ in range(1 if "lat" in c else 6):
                    d = get("action=query&generator=categorymembers&gcmtype=file&gcmlimit=100&prop=coordinates|imageinfo&coprimary=primary&colimit=max&iiprop=extmetadata&iiextmetadatafilter=DateTimeOriginal|ImageDescription&gcmtitle=" + urllib.parse.quote(t) + cont)
                    for p in d.get("query", {}).get("pages", []):
                        g = (p.get("coordinates") or [{}])[0]; m = (p.get("imageinfo") or [{}])[0].get("extmetadata") or {}; y = re.search(r"(?:19|20)\d\d", re.sub(r"<[^>]+>", "", (m.get("DateTimeOriginal") or {}).get("value", ""))); de = re.sub(r"<[^>]+>|\s+", " ", (m.get("ImageDescription") or {}).get("value", ""))[:160]
                        F.append([p["title"][5:][:90], round(g["lat"], 5) if "lat" in g else None, round(g["lon"], 5) if "lat" in g else None, int(y[0]) if y else 0, de if "lat" not in c else ""])
                    if "gcmcontinue" not in (d.get("continue") or {}): break
                    cont = "&gcmcontinue=" + urllib.parse.quote(d["continue"]["gcmcontinue"])
                r["y"] = max([f[3] for f in F if f[3] <= 2026] or [0])
                if "la" in r: pass
                else: r["x"] = [f for f in F if f[1] is not None]
            o.append(r)
    with gzip.open(f"{OUT}/cc_{cc}.json.gz", "wt") as h: json.dump(o, h, ensure_ascii=False, separators=(",", ":"))
    print(cc, "ids", len(o), "with point", sum("la" in r for r in o), "photos", sum(len(r.get("x", [])) for r in o), "req", nreq, "min", int((time.time() - T0) / 60), flush=True)
if C.get("list"):  # only show the sub-categories of some roots
    for t in C["list"]:
        d = get("action=query&list=categorymembers&cmtype=subcat&cmlimit=500&cmtitle=" + urllib.parse.quote(t)); print("D", t, "|".join(m["title"][9:] for m in d.get("query", {}).get("categorymembers", [])), flush=True)
for cc, roots in C.get("cc", {}).items():
    if time.time() - T0 < LIM: one(cc, roots)
