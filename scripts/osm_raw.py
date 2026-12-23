"""Fetch extra OSM categories (forts, bunkers, mines, railway relics, ruined castles/chapels)
for one tile and save raw tagged elements to osm_spots.json. Runs on GitHub Actions.
Usage: python scripts/osm_raw.py "<area>" south west north east"""
import json, sys, time, urllib.parse, urllib.request
EP = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
      "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
area = sys.argv[1]; b = ",".join(sys.argv[2:6])
Q = f"""[out:json][timeout:300];
(
  nwr["historic"="fort"]({b});
  nwr["military"~"^(bunker|fort|barracks)$"]["name"]({b});
  nwr["building"="bunker"]["name"]({b});
  nwr["historic"~"^(bunker|battery|fortification|military)$"]({b});
  nwr["historic"="castle"]["ruins"="yes"]({b});
  nwr["historic"="castle"]["castle_type"~"ruin"]({b});
  nwr["historic"~"^(mine|mine_shaft|mine_adit)$"]({b});
  nwr["headframe"="yes"]({b});
  nwr["man_made"="mineshaft"]["name"]({b});
  nwr["historic"="railway_station"]({b});
  nwr["railway"~"^(abandoned|disused)$"]["tunnel"]["name"]({b});
  nwr["railway"~"^(abandoned|disused)$"]["bridge"]["name"]({b});
  nwr["historic"~"^(church|chapel|monastery|abbey)$"]["ruins"="yes"]({b});
  nwr["building"~"^(church|chapel)$"]["ruins"="yes"]({b});
  nwr["abandoned:place"]({b});
  nwr["historic"="village"]({b});
  nwr["place"~"^(hamlet|village|isolated_dwelling)$"]["abandoned"="yes"]({b});
);
out center tags;"""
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
    t = el.get("tags", {}); c = el.get("center") or {}
    la = el.get("lat", c.get("lat")); lo = el.get("lon", c.get("lon"))
    if la is None: continue
    out.append({"r": f"{el['type']}/{el['id']}", "la": round(la, 6), "lo": round(lo, 6), "tags": t})
print("kept", len(out), flush=True)
json.dump(out, open("osm_spots.json", "w"), ensure_ascii=False)
