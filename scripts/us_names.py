"""OpenStreetMap objects in one US state whose name or lifecycle tags say they are closed, vacant or abandoned but that countries.yml does not catch.
Usage: us_names.py <in.geojsonseq> <out.json>"""
import json, re, sys
from pbf_filter_box import box, ref
A = re.compile(r"abandoned|vacant|\bformer(ly)?\b|\(closed|closed\)|permanently closed|\bruins?\b|ghost town|derelict|condemned|defunct", re.I)
B = re.compile(r"^old .*(school|hospital|jail|prison|mill\b|factory|plant\b|works|foundry|brewery|depot|station|hotel|theat|church|asylum|sanat|infirmary|farm colony|poor|mine\b|quarry|kiln|dam\b|power|armory|mall)", re.I)
K = ("disused:", "abandoned:", "was:", "razed:", "demolished:")
o = []
for line in open(sys.argv[1], encoding="utf-8"):
    line = line.strip("\x1e\n ")
    if not line: continue
    f = json.loads(line); t = f["properties"]; n = t.get("name") or t.get("old_name") or ""
    txt = " ".join(t.get(k, "") for k in ("name", "description", "note", "fixme", "building:condition", "building:use", "alt_name"))
    life = [k for k in t if k.startswith(K[:3]) and not k.startswith(("disused:railway", "abandoned:railway", "disused:highway", "abandoned:highway", "abandoned:aeroway"))]
    if t.get("highway") or t.get("railway") in ("abandoned", "rail", "disused", "razed") or t.get("power") or t.get("waterway"): continue
    if not (A.search(txt) or B.search(n) or life or t.get("vacant") == "yes" or t.get("shop") in ("vacant", "abandoned") or t.get("building") in ("abandoned", "derelict", "vacant") or t.get("abandoned") == "yes" or t.get("disused") == "yes" or (t.get("landuse") == "brownfield" and n)): continue
    b = [999, 999, -999, -999]; box(f["geometry"]["coordinates"], b)
    o.append({"r": ref(str(f["id"])), "la": round((b[1] + b[3]) / 2, 6), "lo": round((b[0] + b[2]) / 2, 6), "tags": {k: v for k, v in t.items() if not k.startswith(("tiger", "gnis", "source", "addr:", "contact"))}})
json.dump(o, open(sys.argv[2], "w"), ensure_ascii=False); print("names", len(o))
