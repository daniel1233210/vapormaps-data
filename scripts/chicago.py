"""City of Chicago open data (data.cityofchicago.org): large buildings that the city recorded as vacant, minus wrecked and since-rebuilt ones.
Usage: chicago.py <outdir>"""
import csv, io, json, math, os, re, sys, time, urllib.parse, urllib.request, collections
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); H = "https://data.cityofchicago.org/resource/"
def q(ds, **p):
    o, off, n = [], 0, 50000
    while True:
        a = {"$" + k: v for k, v in p.items()}; a.update({"$limit": n, "$offset": off, "$order": ":id"}); u = H + ds + ".json?" + urllib.parse.urlencode(a)
        for i in range(5):
            try: d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "vapormaps-import/1.0"}), timeout=240).read()); break
            except Exception as e:
                m = e.read()[:300] if hasattr(e, "read") else ""; print("retry", ds, e, m, flush=True); time.sleep(10 * (i + 1))
        else: raise SystemExit("failed " + ds)
        o += d; off += n
        if len(d) < n: print(ds, len(o), flush=True); return o
print("columns", {d: sorted({k for r in json.loads(urllib.request.urlopen(H + d + ".json?$limit=200", timeout=120).read()) for k in r}) for d in ("syp8-uezg", "kc9i-wq85", "ydr8-5enu", "v6vf-nfxy")}, flush=True)
def area(c):
    s = 0
    for p in c:
        for k, r in enumerate(p):
            la = math.radians(r[0][1]); a = abs(sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1))) / 2 * 111320 ** 2 * math.cos(la); s += a if k == 0 else -a
    return s
def inside(x, y, c):
    z = False
    for p in c:
        r = p[0]; j = len(r) - 1
        for i in range(len(r)):
            if (r[i][1] > y) != (r[j][1] > y) and x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]: z = not z
            j = i
    return z
B = []
for r in q("syp8-uezg"):
    g = r.get("the_geom") or r.get("geom")
    if not g: continue
    c = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]; a = area(c)
    if a < 350 or (r.get('bldg_statu') or 'ACTIVE').upper() not in ('ACTIVE', 'PROPOSED'): continue
    pts = c[0][0]; B.append({"id": r.get("bldg_id"), "c": c, "m2": round(a), "la": sum(p[1] for p in pts) / len(pts), "lo": sum(p[0] for p in pts) / len(pts), **{k: r.get(k) for k in ("bldg_statu", "bldg_name1", "bldg_name2", "comments", "stories", "no_of_unit", "bldg_condi", "vacancy_st", "year_built", "f_add1", "t_add1", "pre_dir1", "st_name1", "st_type1", "demolished") if r.get(k) not in (None, "0", "")}})
print("big footprints", len(B), collections.Counter(b.get("bldg_condi") for b in B).most_common(9), collections.Counter(b.get("vacancy_st") for b in B).most_common(9), flush=True)
G = collections.defaultdict(list)
for b in B:
    xs = [p[0] for q_ in b["c"] for p in q_[0]]; ys = [p[1] for q_ in b["c"] for p in q_[0]]; b["bb"] = (min(xs), min(ys), max(xs), max(ys))
    for i in range(int(b["bb"][0] * 500) - 1, int(b["bb"][2] * 500) + 2):
        for j in range(int(b["bb"][1] * 500) - 1, int(b["bb"][3] * 500) + 2): G[i, j].append(b)
A = collections.defaultdict(list)
for b in B:
    if b.get("st_name1") and b.get("f_add1"): A[(b.get("pre_dir1", ""), b["st_name1"].upper())].append((int(float(b["f_add1"])), int(float(b.get("t_add1") or b["f_add1"])), b))
def find(la, lo, tol=12):
    best, bd = None, tol
    for b in G.get((int(lo * 500), int(la * 500)), []):
        if inside(lo, la, b["c"]): return b
        d = min(math.hypot((p[0] - lo) * 82800, (p[1] - la) * 111320) for q_ in b["c"] for p in q_[0])
        if d < bd: best, bd = b, d
    return best
def byaddr(s):
    m = re.match(r"(\d+) ([NSEW]) (.+?)(?: (ST|AVE|BLVD|RD|DR|PL|CT|PKWY|TER|HWY|LN|WAY|SQ|EXPY))?$", (s or "").upper().strip())
    if not m: return None
    n = int(m[1])
    for f, t, b in A.get((m[2], m[3]), []):
        if f <= n <= max(t, f) and (n - f) % 2 == 0: return b
ev = collections.defaultdict(lambda: collections.defaultdict(list))
def add(kind, r, date, addr, info=""):
    try: la, lo = float(r["latitude"]), float(r["longitude"])
    except Exception: la = None
    b = byaddr(addr) or (find(la, lo) if la else None)
    if b: ev[b["id"]][kind].append(((date or "")[:10], (addr or "")[:60], str(info)[:140]))
for r in q("kc9i-wq85"): add("violation", r, r.get("issued_date") or r.get("violation_date") or r.get("last_hearing_date"), r.get("property_address") or r.get("address"), r.get("disposition_description") or "")
for r in q("v6vf-nfxy", select="sr_type,status,created_date,street_address,latitude,longitude", where="sr_type like '%Vacant/Abandoned Building%' and created_date > '2021-01-01'"): add("complaint", r, r.get("created_date"), r.get("street_address"), r.get("status"))
for r in q("22u3-xenr", select="violation_date,violation_code,violation_description,violation_inspector_comments,address,latitude,longitude,inspection_status", where="violation_date > '2021-06-01' and (upper(violation_description) like '%VACANT%' or upper(violation_inspector_comments) like '%VACANT%')"):
    add("inspector", r, r.get("violation_date"), r.get("address"), (r.get("violation_code") or "") + "|" + (r.get("violation_description") or "")[:40] + "|" + (r.get("violation_inspector_comments") or ""))
for r in q("ydr8-5enu", select="permit_type,issue_date,street_number,street_direction,street_name,latitude,longitude,reported_cost,work_description", where="issue_date > '2008-06-01' and (permit_type like '%WRECK%' or reported_cost > 150000)"):
    add("wreck" if "WRECK" in r["permit_type"] else "works", r, r.get("issue_date"), " ".join(str(r.get(k, "")) for k in ("street_number", "street_direction", "street_name")), r.get("work_description"))
o = []
for b in B:
    e = ev.get(b["id"], {}); bad = (b.get("bldg_condi") or "").upper().startswith(("UNINHAB", "NEEDS MAJ")) or "VACANT" in (b.get("vacancy_st") or "").upper()
    if not (bad or "violation" in e or "complaint" in e or "inspector" in e) : continue
    x = {k: v for k, v in b.items() if k not in ("c", "bb")}; x.update({k: sorted(v)[-4:] for k, v in e.items()}); x["n_v"] = len(e.get("violation", [])); x["n_c"] = len(e.get("complaint", [])); x["n_i"] = len(e.get("inspector", [])); o.append(x)
H = "https://datacatalog.cookcountyil.gov/resource/"
P = collections.defaultdict(list)
for r in q("nj4t-kc8j", select="pin,class,lat,lon", where="year='2024' and not starts_with(class,'2') and lat between 41.62 and 42.05 and lon between -87.95 and -87.5"):
    try: P[int(float(r["lat"]) * 500), int(float(r["lon"]) * 500)].append((float(r["lat"]), float(r["lon"]), r["class"]))
    except Exception: pass
by = {b["id"]: b for b in B}
for x in o:
    b = by[x["id"]]; cl = collections.Counter(); near = []
    for i in range(int(x["la"] * 500) - 1, int(x["la"] * 500) + 2):
        for j in range(int(x["lo"] * 500) - 1, int(x["lo"] * 500) + 2):
            for la, lo, c in P.get((i, j), []):
                if inside(lo, la, b["c"]): cl[c] += 1
                else: near.append((math.hypot((la - x["la"]) * 111320, (lo - x["lo"]) * 82800), c))
    x["class"] = [c for c, _ in cl.most_common(3)]; x["near"] = [(round(d), c) for d, c in sorted(near)[:2]]
json.dump(o, open(OUT + "/il_chicago.json", "w")); print("candidates", len(o), "without wrecking", sum("wreck" not in x for x in o))
