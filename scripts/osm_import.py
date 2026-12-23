"""Fetch abandoned / ruined / derelict buildings from OpenStreetMap for one area
and write a filtered list to osm_spots.json. Runs on GitHub Actions.

Usage: python scripts/osm_import.py "<area name>" south west north east
"""
import json
import sys
import time
import urllib.parse
import urllib.request

ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]

area_name = sys.argv[1]
s, w, n, e = (float(x) for x in sys.argv[2:6])
bbox = f"{s},{w},{n},{e}"

QUERY = f"""[out:json][timeout:240];
(
  nwr["abandoned"="yes"]({bbox});
  nwr["building"="ruins"]({bbox});
  nwr["ruins"="yes"]({bbox});
  nwr["historic"="ruins"]({bbox});
  nwr["disused"="yes"]({bbox});
  nwr["abandoned:building"]({bbox});
  nwr["disused:building"]({bbox});
  nwr["abandoned:amenity"]({bbox});
  nwr["disused:amenity"]({bbox});
  nwr["abandoned:man_made"]({bbox});
  nwr["disused:man_made"]({bbox});
  nwr["abandoned:railway"="station"]({bbox});
  nwr["disused:railway"="station"]({bbox});
);
out center tags;"""

SKIP_HISTORIC = {"castle", "archaeological_site", "monument", "memorial", "church", "wayside_cross",
                 "boundary_stone", "milestone", "tomb", "city_gate", "citywalls", "fort", "abbey", "manor"}
INDUSTRIAL_WORDS = ("industrial", "factory", "warehouse", "works", "mill", "mine", "quarry", "railway", "station",
                    "bunker", "military", "power", "gasometer", "silo", "tower", "chimney", "depot", "shed", "hangar",
                    "brewery", "distillery", "dock", "pumping")


def fetch():
    data = urllib.parse.urlencode({"data": QUERY}).encode()
    for attempt in range(8):
        url = ENDPOINTS[attempt % len(ENDPOINTS)]
        try:
            print(f"Querying {url} (attempt {attempt + 1})", flush=True)
            req = urllib.request.Request(url, data=data, headers={"User-Agent": "vapormaps-import/1.0"})
            with urllib.request.urlopen(req, timeout=330) as r:
                return json.load(r)["elements"]
        except Exception as ex:  # noqa: BLE001
            print(f"  failed: {ex}", flush=True)
            time.sleep(30)
    raise SystemExit("Overpass unavailable")


JUNK_AMENITY = {"telephone", "post_box", "toilets", "drinking_water", "bench", "waste_basket", "bicycle_parking",
                "parking", "vending_machine", "atm", "fountain", "clock", "recycling", "shelter", "bus_station",
                "parking_space", "letter_box", "grit_bin", "charging_station", "taxi", "bicycle_rental"}


# Closed businesses in normal buildings are vacant units, not urbex. Only keep
# disused/abandoned amenities that are usually whole standalone buildings.
KEEP_AMENITY = {"school", "hospital", "community_centre", "police", "fire_station", "prison", "cinema", "theatre",
                "swimming_pool", "place_of_worship", "college", "university", "nursing_home", "clinic", "townhall",
                "courthouse", "library", "arts_centre", "social_facility", "kindergarten"}


def classify(t):
    """Return (keep, type, reason)."""
    for k in ("disused:amenity", "abandoned:amenity", "amenity"):
        if t.get(k) in JUNK_AMENITY:
            return False, None, "street furniture (phone box, post box...)"
    for k in ("disused:amenity", "abandoned:amenity"):
        if k in t and t[k] not in KEEP_AMENITY and "building" not in t:
            return False, None, "closed business (vacant unit)"
    if t.get("disused") == "yes" and not any(k in t for k in ("building", "disused:building")):
        return False, None, "disused non-building"
    if t.get("historic") in SKIP_HISTORIC:
        return False, None, "heritage site"
    if "tourism" in t or t.get("building") in ("church", "chapel", "cathedral"):
        return False, None, "tourist/religious"
    if any(k.startswith("disused:shop") or k == "disused:shop" for k in t) and "building" not in t:
        return False, None, "vacant shop unit"
    buildingish = (
        "building" in t or "abandoned:building" in t or "disused:building" in t
        or any(k.startswith(("abandoned:", "disused:")) and k.split(":")[1] in ("amenity", "man_made", "railway") for k in t)
        or t.get("ruins") == "yes" or t.get("historic") == "ruins"
    )
    if not buildingish:
        return False, None, "not a building (line/area/object)"
    text = " ".join(f"{k}={v}" for k, v in t.items()).lower()
    if t.get("building") == "ruins" or t.get("ruins") == "yes" or t.get("historic") == "ruins":
        kind = "ruin"
    elif any(wd in text for wd in INDUSTRIAL_WORDS):
        kind = "industrial"
    else:
        kind = "derelict"
    return True, kind, "ok"


def main():
    els = fetch()
    print(f"Raw OSM results: {len(els)}", flush=True)
    kept, reasons = [], {}
    for el in els:
        t = el.get("tags", {})
        lat = el.get("lat") or (el.get("center") or {}).get("lat")
        lon = el.get("lon") or (el.get("center") or {}).get("lon")
        if lat is None or lon is None:
            continue
        keep, kind, why = classify(t)
        reasons[why] = reasons.get(why, 0) + 1
        if not keep:
            continue
        name = (t.get("name") or t.get("old_name") or t.get("abandoned:name") or "").strip()
        tagbits = ", ".join(f"{k}={v}" for k, v in t.items()
                            if k in ("building", "historic", "ruins", "abandoned", "disused") or k.startswith(("abandoned:", "disused:")))
        kept.append({
            "osm_ref": f"{el['type']}/{el['id']}",
            "name": (name or {"ruin": "Unnamed ruin", "industrial": "Unnamed industrial site", "derelict": "Unnamed derelict building"}[kind])[:80],
            "named": bool(name),
            "area": area_name,
            "lat": round(lat, 6), "lng": round(lon, 6),
            "type": kind,
            "description": ("Imported from OpenStreetMap, not yet checked. OSM tags: " + tagbits)[:1000],
        })
    print("Filter results:", json.dumps(reasons), flush=True)
    by_type = {}
    for k in kept:
        by_type[k["type"]] = by_type.get(k["type"], 0) + 1
    tagcount = {}
    for k in kept:
        tagcount[k["description"].split("OSM tags: ")[1][:60]] = tagcount.get(k["description"].split("OSM tags: ")[1][:60], 0) + 1
    print("Top tag combos:", flush=True)
    for combo, c in sorted(tagcount.items(), key=lambda x: -x[1])[:25]:
        print(f"  {c:4d}  {combo}", flush=True)
    print(f"Kept {len(kept)} ({sum(k['named'] for k in kept)} named). By type: {json.dumps(by_type)}", flush=True)
    with open("osm_spots.json", "w") as f:
        json.dump(kept, f)


if __name__ == "__main__":
    main()
