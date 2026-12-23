"""Fetch abandoned/ruined/disused buildings with their bounding box (to estimate size) for one tile.
Usage: python scripts/osm_big.py "<area>" south west north east  -> osm_spots.json"""
import json, sys, time, urllib.parse, urllib.request, math
EP = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
      "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
b = ",".join(sys.argv[2:6])
Q = f"""[out:json][timeout:300];
(
  way["building"]["building"!="yes"]["ruins"="yes"]({b});
  way["building"="ruins"]({b});
  way["building"]["abandoned"="yes"]({b});
  way["building"]["historic"="ruins"]({b});
  way["abandoned:building"]({b});
  way["disused:building"]({b});
  way["building"="yes"]["ruins"="yes"]({b});
);
out tags bb;"""
def fetch():
    data = urllib.parse.urlencode({"data": Q}).encode()
    for i in range(8):
        try:
            print("try", EP[i % 4], flush=True)
            req = urllib.request.Request(EP[i % 4], data=data, headers={"User-Agent": "vapormaps-import/1.0"})
            with urllib.request.urlopen(req, timeout=360) as r: return json.load(r)["elements"]
        except Exception as ex: print("failed", ex, flush=True); time.sleep(30)
    raise SystemExit("Overpass unavailable")
out = []
for el in fetch():
    bb = el.get("bounds")
    if not bb: continue
    la = (bb["minlat"] + bb["maxlat"]) / 2; lo = (bb["minlon"] + bb["maxlon"]) / 2
    h = (bb["maxlat"] - bb["minlat"]) * 111320; w = (bb["maxlon"] - bb["minlon"]) * 111320 * math.cos(math.radians(la))
    area = h * w
    if area < 250: continue          # drop small cottages/sheds early (bbox area, m2)
    out.append({"r": f"way/{el['id']}", "la": round(la, 6), "lo": round(lo, 6), "m2": round(area), "tags": el.get("tags", {})})
print("kept", len(out), flush=True)
json.dump(out, open("osm_spots.json", "w"), ensure_ascii=False)
