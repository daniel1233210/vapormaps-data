"""Turn an osmium-exported GeoJSONSeq of candidate objects into main/raw/big lists.
Same rules as osm_import.py / osm_raw.py / osm_big.py. Usage: pbf_filter.py <code> <in.geojsonseq> <outdir>"""
import json, math, os, sys
code, src, out = sys.argv[1:4]
sys.argv = ["osm_import.py", code, "0", "0", "0", "0"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from osm_import import classify

def box(c, b):
    if isinstance(c[0], (int, float)):
        b[0] = min(b[0], c[0]); b[1] = min(b[1], c[1]); b[2] = max(b[2], c[0]); b[3] = max(b[3], c[1])
    else:
        for x in c: box(x, b)

def ref(i):
    k, n = i[0], int(i[1:])
    if k == "a": return ("relation/%d" % ((n - 1) // 2)) if n % 2 else ("way/%d" % (n // 2))
    return {"n": "node", "w": "way", "r": "relation"}[k] + "/%d" % n

def is_main(t):
    return (t.get("abandoned") == "yes" or t.get("building") == "ruins" or t.get("ruins") == "yes" or t.get("historic") == "ruins"
            or t.get("disused") == "yes" or any(k in t for k in ("abandoned:building", "disused:building", "abandoned:amenity",
            "disused:amenity", "abandoned:man_made", "disused:man_made"))
            or t.get("abandoned:railway") == "station" or t.get("disused:railway") == "station")

def is_raw(t):
    h, n, r = t.get("historic"), "name" in t, t.get("ruins") == "yes"
    rail = t.get("railway") in ("abandoned", "disused") and n
    return bool(h in ("fort", "bunker", "battery", "fortification", "military", "mine", "mine_shaft", "mine_adit", "railway_station", "village")
        or (t.get("military") in ("bunker", "fort", "barracks") and n) or (t.get("building") == "bunker" and n)
        or (h == "castle" and (r or "ruin" in t.get("castle_type", ""))) or t.get("headframe") == "yes"
        or (t.get("man_made") == "mineshaft" and n) or (rail and ("tunnel" in t or "bridge" in t))
        or (h in ("church", "chapel", "monastery", "abbey") and r) or (t.get("building") in ("church", "chapel") and r)
        or "abandoned:place" in t or (t.get("place") in ("hamlet", "village", "isolated_dwelling") and t.get("abandoned") == "yes"))

def is_big(t):
    return ("building" in t and (t.get("ruins") == "yes" or t.get("abandoned") == "yes" or t.get("historic") == "ruins")
            ) or t.get("building") == "ruins" or "abandoned:building" in t or "disused:building" in t

main, raw, big = {}, {}, {}
for line in open(src, encoding="utf-8"):
    line = line.strip("\x1e\n ")
    if not line: continue
    f = json.loads(line); t = f["properties"]; r = ref(str(f["id"]))
    b = [999, 999, -999, -999]; box(f["geometry"]["coordinates"], b)
    la, lo = round((b[1] + b[3]) / 2, 6), round((b[0] + b[2]) / 2, 6)
    if is_main(t) and r not in main:
        keep, kind, _ = classify(t)
        if keep:
            nm = (t.get("name") or t.get("old_name") or t.get("abandoned:name") or "").strip()
            g = ", ".join(f"{k}={v}" for k, v in t.items() if k in ("building", "historic", "ruins", "abandoned", "disused") or k.startswith(("abandoned:", "disused:")))
            main[r] = {"osm_ref": r, "name": (nm or "Unnamed " + kind)[:80], "named": bool(nm), "area": code, "lat": la, "lng": lo,
                       "type": kind, "description": ("Imported from OpenStreetMap, not yet checked. OSM tags: " + g)[:1000]}
    if is_raw(t) and r not in raw: raw[r] = {"r": r, "la": la, "lo": lo, "tags": t}
    if is_big(t) and r.startswith("way/") and r not in big:
        m2 = (b[3] - b[1]) * 111320 * (b[2] - b[0]) * 111320 * math.cos(math.radians(la))
        if m2 >= 250: big[r] = {"r": r, "la": la, "lo": lo, "m2": round(m2), "tags": t}
for k, d in (("main", main), ("raw", raw), ("big", big)):
    os.makedirs(f"{out}/{k}", exist_ok=True)
    json.dump(list(d.values()), open(f"{out}/{k}/{code}.json", "w"), ensure_ascii=False)
    print(k, len(d), flush=True)
