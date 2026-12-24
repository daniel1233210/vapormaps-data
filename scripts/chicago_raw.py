"""Raw rows from City of Chicago open data (data.cityofchicago.org) about vacant buildings, permits and footprints. Usage: chicago_raw.py <outdir>"""
import gzip, json, math, os, sys, time, urllib.parse, urllib.request, collections
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); H = "https://data.cityofchicago.org/resource/"
def get(u):
    for i in range(6):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "vapormaps-import/1.0"}), timeout=240).read())
        except Exception as e:
            print("retry", u[:120], e, e.read()[:200] if hasattr(e, "read") else "", flush=True); time.sleep(8 * (i + 1))
    return None
def q(ds, **p):
    o, off, n = [], 0, 50000
    while True:
        a = {"$" + k: v for k, v in p.items()}; a.update({"$limit": n, "$offset": off, "$order": ":id"})
        d = get(H + ds + ".json?" + urllib.parse.urlencode(a))
        if d is None: print("FAILED", ds, flush=True); return o
        o += d; off += n
        if len(d) < n: print(ds, len(o), flush=True); return o
def save(n, d):
    with gzip.open(f"{OUT}/chi_{n}.json.gz", "wt") as f: json.dump(d, f)
    print("saved", n, len(d), os.path.getsize(f"{OUT}/chi_{n}.json.gz"), flush=True)
r311 = q("v6vf-nfxy", select="sr_type,status,created_date,closed_date,street_address,latitude,longitude,duplicate,community_area", where="sr_type like '%Vacant/Abandoned Building%'"); save("311", r311)
old = q("7nii-7srd"); print(sorted({k for r in old[:300] for k in r}), flush=True); save("old311", old)
save("viol", q("22u3-xenr", select="violation_date,violation_code,violation_description,violation_inspector_comments,violation_status,address,latitude,longitude", where="violation_date > '2014-01-01' and (upper(violation_description) like '%VACANT%' or upper(violation_inspector_comments) like '%VACANT%' or upper(violation_inspector_comments) like '%ABANDON%')"))
save("permits", q("ydr8-5enu", select="permit_type,issue_date,street_number,street_direction,street_name,latitude,longitude,reported_cost,work_description", where="issue_date > '2010-01-01' and (permit_type like '%WRECK%' or permit_type like '%NEW CONSTR%' or permit_type like '%RENOV%' or reported_cost > 15000)"))
G = collections.defaultdict(list)
for r in r311:
    if (r.get("created_date") or "") > "2024" and r.get("latitude"): la, lo = float(r["latitude"]), float(r["longitude"]); G[round(la * 2000), round(lo * 2000)].append((la, lo))
F = []; off = 0
while True:
    d = get(H + "syp8-uezg.json?" + urllib.parse.urlencode({"$limit": 50000, "$offset": off, "$order": ":id"}))
    if not d: break
    for r in d:
        g = r.get("the_geom") or {}; c = g.get("coordinates")
        if not c: continue
        ring = c[0][0] if g["type"] == "MultiPolygon" else c[0]; la = sum(p[1] for p in ring) / len(ring); lo = sum(p[0] for p in ring) / len(ring); k = (round(la * 2000), round(lo * 2000))
        if any(math.hypot((la - a) * 111320, (lo - b) * 82800) < 45 for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in G.get((k[0] + i, k[1] + j), [])):
            ar = abs(sum(ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1] for i in range(len(ring) - 1))) / 2 * 111320 ** 2 * math.cos(math.radians(la))
            F.append({"la": round(la, 6), "lo": round(lo, 6), "m2": round(ar), **{x: r[x] for x in ("bldg_id", "bldg_statu", "bldg_name1", "stories", "no_of_unit", "bldg_condi", "vacancy_st", "year_built", "f_add1", "t_add1", "pre_dir1", "st_name1", "st_type1", "demolished", "non_standa") if r.get(x)}})
    off += 50000
    if len(d) < 50000: break
print("footprints read", off, flush=True); save("footprints", F)
