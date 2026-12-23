"""List hotels/resorts from an osmium GeoJSONSeq: closed ones (disused:/abandoned: tags) and plain ones for name lookup.
Usage: tour_filter.py <code> <in.geojsonseq> <out.json>"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def box(c, b):
    if isinstance(c[0], (int, float)):
        b[0] = min(b[0], c[0]); b[1] = min(b[1], c[1]); b[2] = max(b[2], c[0]); b[3] = max(b[3], c[1])
    else:
        for x in c: box(x, b)
def ref(i):
    k, n = i[0], int(i[1:])
    if k == "a": return ("relation/%d" % ((n - 1) // 2)) if n % 2 else ("way/%d" % (n // 2))
    return {"n": "node", "w": "way", "r": "relation"}[k] + "/%d" % n
o = {}
for line in open(sys.argv[2], encoding="utf-8"):
    line = line.strip("\x1e\n ")
    if not line: continue
    f = json.loads(line); t = f["properties"]
    b = [999, 999, -999, -999]; box(f["geometry"]["coordinates"], b)
    closed = any(k.startswith(("disused:", "abandoned:")) for k in t) or t.get("disused") == "yes" or t.get("abandoned") == "yes" or t.get("ruins") == "yes"
    r = ref(str(f["id"])); o[r] = {"r": r, "la": round((b[1]+b[3])/2, 6), "lo": round((b[0]+b[2])/2, 6), "closed": closed, "tags": t}
json.dump(list(o.values()), open(sys.argv[3], "w"), ensure_ascii=False)
print("hotels", len(o), "closed", sum(x["closed"] for x in o.values()))
