"""Find coordinates for public addresses and place names. Usage: geo_file.py <config file in scripts/config: {addr:[..US addresses..], place:[..names..]}>"""
import json,sys,time,urllib.parse,urllib.request
C=json.load(open('scripts/config/'+sys.argv[1]))
def get(u):
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"vapormaps-import/1.0"}),timeout=40))
        except Exception as e: err=e; time.sleep(3)
    return None
def nom(q):
    r=get("https://nominatim.openstreetmap.org/search?"+urllib.parse.urlencode({"q":q,"format":"jsonv2","limit":2,"countrycodes":"us"})) or []; time.sleep(1.2)
    for x in r: print("GEO N",q,"|",x["lat"],x["lon"],"|",x["category"],x["type"],x["display_name"][:80],flush=True)
    if not r: print("GEO N",q,"| none",flush=True)
for q in C.get('addr',[]):
    r=get("https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?"+urllib.parse.urlencode({"address":q,"benchmark":"Public_AR_Current","format":"json"}))
    m=((r or {}).get('result') or {}).get('addressMatches') or []
    if m: print("GEO C",q,"|",m[0]['coordinates']['y'],m[0]['coordinates']['x'],"|",m[0]['matchedAddress'],flush=True)
    else: nom(q)
for q in C.get('place',[]): nom(q)
