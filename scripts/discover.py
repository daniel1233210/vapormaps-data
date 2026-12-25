"""Search ArcGIS Online and Socrata for public layers about vacant/abandoned buildings, and describe each layer. Usage: discover.py <outdir>"""
import json, sys, os, urllib.parse, urllib.request, time
OUT = sys.argv[1]; ST = sys.argv[2] if len(sys.argv) > 2 else ""; os.makedirs(OUT, exist_ok=True)
def get(u, t=40):
    for i in range(2):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "vapormaps-import/1.0"}), timeout=t).read())
        except Exception as e: err = str(e)[:80]; time.sleep(2)
    return {"err": err}
BOX = {"in": "-88.1,37.77,-84.78,41.77", "il": "-91.52,36.97,-87.0,42.51"}
WORDS = ["vacant abandoned", "vacant buildings", "vacant structures", "vacant houses", "vacant properties", "abandoned", "abandoned houses", "blight", "demolition", "unsafe buildings", "unsafe structures", "dilapidated", "condemned", "land bank", "code violations", "code enforcement", "housing condition", "parcel survey", "windshield survey", "brownfields", "boarded", "derelict", "foreclosure vacant", "tax sale", "surplus property", "vacant commercial", "vacant industrial"]
CITY = {"oh": "Cleveland;Cincinnati;Columbus Ohio;Toledo;Akron;Dayton;Youngstown;Canton Ohio;Lima Ohio;Mansfield Ohio;Springfield Ohio;Zanesville;Portsmouth Ohio;Warren Ohio;Lorain;Elyria;Middletown Ohio;Hamilton Ohio;Sandusky;Marion Ohio;Steubenville;East Cleveland;Euclid;Cuyahoga;Mahoning;Trumbull;Lucas County;Montgomery County Ohio;Ohio"}
CITY["mi"] = "Detroit;Flint Michigan;Saginaw;Pontiac Michigan;Highland Park Michigan;Hamtramck;Lansing Michigan;Grand Rapids Michigan;Kalamazoo;Benton Harbor;Battle Creek;Jackson Michigan;Muskegon;Bay City Michigan;Inkster;River Rouge;Ecorse;Wayne County Michigan;Genesee County;Port Huron;Marquette Michigan;Calumet Michigan;Houghton County;Adrian Michigan;Monroe Michigan;Ypsilanti;Michigan land bank;SEMCOG"
BOX["mi"] = "-90.42,41.69,-82.4,47.5"
CITY["wi"] = "Milwaukee;Racine;Kenosha;Beloit;Janesville;Madison Wisconsin;Green Bay;Superior Wisconsin;Sheboygan;Oshkosh;La Crosse Wisconsin;Wausau;Fond du Lac;Appleton;Eau Claire;Waukesha;West Allis;Manitowoc;Marinette;Ashland Wisconsin;Wisconsin historic;Wisconsin brownfields"
BOX["wi"] = "-92.9,42.49,-86.8,47.1"
CITY["ky"] = "Louisville;Jefferson County Kentucky;Lexington Kentucky;Covington Kentucky;Newport Kentucky;Owensboro;Bowling Green Kentucky;Paducah;Ashland Kentucky;Hopkinsville;Henderson Kentucky;Frankfort Kentucky;Richmond Kentucky;Middlesboro;Harlan Kentucky;Hazard Kentucky;Pikeville;Kentucky coal;Kentucky brownfields;Kentucky historic;Kenton County"
BOX["ky"] = "-89.58,36.49,-81.96,39.15"
CITY["pa"] = "Philadelphia;Pittsburgh;Allegheny County;Scranton;Wilkes-Barre;Reading Pennsylvania;Erie Pennsylvania;Johnstown Pennsylvania;Allentown;Bethlehem Pennsylvania;Harrisburg;Chester Pennsylvania;McKeesport;Lancaster Pennsylvania;York Pennsylvania;Altoona;Hazleton;New Castle Pennsylvania;Norristown;Luzerne County;Lackawanna County;Schuylkill County;Westmoreland County Pennsylvania;Cambria County;Pennsylvania abandoned mine;Pennsylvania brownfields;Pennsylvania historic"
BOX["pa"] = "-80.53,39.71,-74.68,42.28"
BOX["oh"] = "-84.82,38.40,-80.52,41.98"
CITY["wv"] = "Charleston West Virginia;Huntington West Virginia;Wheeling;Parkersburg;Morgantown;Fairmont West Virginia;Clarksburg West Virginia;Weirton;Beckley;Bluefield;Welch West Virginia;McDowell County;Logan County West Virginia;Mingo County;Fayette County West Virginia;Kanawha County;Cabell County;Raleigh County;Martinsburg;Moundsville;West Virginia abandoned;West Virginia coal;West Virginia historic;West Virginia brownfields;New River Gorge"
BOX["wv"] = "-82.65,37.2,-77.71,40.64"
CITY["ny"] = "Buffalo;Rochester New York;Syracuse;Albany;Schenectady;Troy New York;Utica New York;Binghamton;Niagara Falls;Yonkers;Newburgh;Poughkeepsie;Kingston New York;Jamestown New York;Elmira;Amsterdam New York;Gloversville;Rome New York;Auburn New York;Lackawanna New York;Watertown New York;Mount Vernon New York;New York City;Brooklyn;Bronx;Staten Island;Queens;Long Island;Erie County New York;Monroe County New York;Onondaga County;Sullivan County New York;Catskills;New York State tax parcels;New York historic;New York brownfields"
BOX["ny"] = "-79.77,40.49,-71.85,45.02"
CITY["va"] = "Richmond Virginia;Petersburg Virginia;Norfolk;Portsmouth Virginia;Newport News;Hampton Virginia;Roanoke;Danville Virginia;Lynchburg;Martinsville Virginia;Hopewell Virginia;Suffolk Virginia;Chesapeake Virginia;Virginia Beach;Staunton;Winchester Virginia;Bristol Virginia;Wise County;Buchanan County;Henrico;Chesterfield County;Fairfax County;Virginia abandoned mine;Virginia historic;Virginia brownfields;Charlottesville;Emporia Virginia"
BOX["va"] = "-83.68,36.54,-75.24,39.47"
CITY["md"] = "Baltimore;Baltimore County;Cumberland Maryland;Hagerstown;Frederick Maryland;Salisbury Maryland;Cambridge Maryland;Annapolis;Prince George's County;Montgomery County Maryland;Anne Arundel;Harford County;Cecil County;Allegany County Maryland;Garrett County;Washington County Maryland;Wicomico;Dorchester County Maryland;Somerset County Maryland;Maryland historic;Maryland brownfields;Maryland abandoned mine;Maryland land bank"
BOX["md"] = "-79.49,37.88,-75.04,39.73"
CITY["nc"] = "Charlotte;Raleigh;Durham North Carolina;Greensboro;Winston-Salem;Fayetteville North Carolina;Wilmington North Carolina;High Point;Asheville;Gastonia;Rocky Mount;Wilson North Carolina;Goldsboro;Kinston;Greenville North Carolina;New Bern;Burlington North Carolina;Salisbury North Carolina;Lumberton;Laurinburg;Henderson North Carolina;Elizabeth City;Statesville;Hickory North Carolina;Concord North Carolina;Kannapolis;Eden North Carolina;Reidsville;Lexington North Carolina;Thomasville North Carolina;Roanoke Rapids;Buncombe County;Mecklenburg County;Robeson County;Forsyth County North Carolina;Guilford County;Edgecombe County;North Carolina historic;North Carolina brownfields"
BOX["nc"] = "-84.33,33.75,-75.4,36.59"
CITY["de"] = "Wilmington Delaware;New Castle County;Dover Delaware;Kent County Delaware;Sussex County Delaware;Newark Delaware;Seaford Delaware;Laurel Delaware;Milford Delaware;Delaware historic;Delaware brownfields;Delaware land bank"
BOX["de"] = "-75.8,38.44,-74.98,39.85"
CITY["nj"] = "Newark New Jersey;Camden New Jersey;Trenton;Paterson;Jersey City;Atlantic City;Elizabeth New Jersey;Irvington New Jersey;East Orange;Orange New Jersey;Passaic;Asbury Park;Plainfield New Jersey;Bridgeton;Salem New Jersey;Vineland;Millville New Jersey;Perth Amboy;New Brunswick;Gloucester County New Jersey;Camden County New Jersey;Mercer County New Jersey;Essex County New Jersey;Cumberland County New Jersey;Atlantic County;Burlington County New Jersey;Pleasantville New Jersey;New Jersey abandoned properties;New Jersey historic;New Jersey brownfields;New Jersey parcels"
BOX["nj"] = "-75.57,38.92,-73.88,41.36"
HX = {}
if ST:  # new states: box from scripts/states.json, cities and Socrata hosts from scripts/config/cities_<st>.json
    b = json.load(open("scripts/states.json"))[ST]["box"]; BOX.setdefault(ST, f"{b[1]},{b[0]},{b[3]},{b[2]}")
    if os.path.exists(f"scripts/config/cities_{ST}.json"): q = json.load(open(f"scripts/config/cities_{ST}.json")); CITY[ST] = ";".join(q["cities"]); HX = {ST: q.get("hosts", [])}
    BOX = {ST: BOX[ST]}
S = {}
for st, box in BOX.items():
    for w in WORDS:
        d = get("https://www.arcgis.com/sharing/rest/search?" + urllib.parse.urlencode({"q": f'({w}) AND (type:"Feature Service" OR type:"Map Service" OR type:"CSV" OR type:"Shapefile")', "bbox": box, "num": 100, "f": "json"}))
        for r in d.get("results", []):
            e = r.get("extent") or [[-180, -90], [180, 90]]
            if e and (e[1][0] - e[0][0] > 9 or e[1][1] - e[0][1] > 7): continue
            S.setdefault(r["id"], dict(st=st, title=r["title"], type=r["type"], url=r.get("url"), owner=r["owner"], mod=time.strftime("%Y-%m", time.gmtime(r["modified"] / 1000)), ext=[[round(c, 2) for c in p] for p in e], snip=(r.get("snippet") or "")[:140]))
for st in BOX:
    for c in CITY.get(st, "").split(";"):
        if not c: continue
        for w in ("vacant OR abandoned OR condemned OR blight", "demolition OR nuisance OR unsafe", '"code enforcement" OR violations OR "property survey" OR "building footprints"'):
            d = get("https://www.arcgis.com/sharing/rest/search?" + urllib.parse.urlencode({"q": f'"{c}" AND ({w}) AND type:"Feature Service"', "num": 60, "f": "json"}))
            x0, y0, x1, y1 = map(float, BOX[st].split(","))
            for r in d.get("results", []):
                e = r.get("extent") or []
                if e and not (x0 - .5 <= e[0][0] and e[1][0] <= x1 + .5 and y0 - .5 <= e[0][1] and e[1][1] <= y1 + .5): continue
                S.setdefault(r["id"], dict(st=st, title=r["title"], type=r["type"], url=r.get("url"), owner=r["owner"], mod=time.strftime("%Y-%m", time.gmtime(r["modified"] / 1000)), ext=[[round(q, 2) for q in p] for p in e], snip=(r.get("snippet") or "")[:140]))
print("items", len(S), flush=True)
from concurrent.futures import ThreadPoolExecutor
def desc(r):
    r["layers"] = []
    if not (r["url"] and "Service" in r["type"]): return
    base = r["url"].rstrip("/"); m = get(base + "?f=json", 25); ls = m.get("layers") or ([m] if m.get("fields") else [])
    for l in ls[:12]:
        u = base if m.get("fields") else f"{base}/{l['id']}"
        c = get(u + "/query?where=1%3D1&returnCountOnly=true&f=json", 25).get("count"); f = m.get("fields") or get(u + "?f=json", 25).get("fields") or []
        r["layers"].append([u, l.get("name"), c, [x["name"] for x in f][:45]])
with ThreadPoolExecutor(12) as ex: list(ex.map(desc, S.values()))
json.dump(S, open(OUT + f"/discover{"_" + ST if ST else ""}.json", "w"), indent=0)
HOSTS = dict(oh=("data.cincinnati-oh.gov", "data.columbus.gov", "opendata.dayton.gov"), wi=("data.cityofmadison.com",), ky=("data.louisvilleky.gov", "data.lexingtonky.gov"), ny=("data.cityofnewyork.us", "data.buffalony.gov", "data.ny.gov", "data.syrgov.net"), va=("data.norfolk.gov", "data.richmondgov.com", "data.virginia.gov"), md=("opendata.maryland.gov", "data.montgomerycountymd.gov", "data.princegeorgescountymd.gov", "data.howardcountymd.gov"), nc=("data.townofcary.org", "data.buncombecounty.org"), de=("data.delaware.gov",), nj=("data.nj.gov", "data.jerseycitynj.gov"))
HOSTS.update({k: v for k, v in HX.items() if v})
if ST in HOSTS:
    for host in HOSTS[ST]:
        for w in ("vacant", "condemned", "code enforcement", "demolition", "abandoned", "unsafe building", "vacate order", "derelict"):
            d = get("https://api.us.socrata.com/api/catalog/v1?" + urllib.parse.urlencode({"domains": host, "q": w, "limit": 20}))
            for x in d.get("results", []): print("SOC", host, x["resource"]["name"], x["resource"]["id"], x["resource"].get("updatedAt", "")[:10], x["resource"].get("columns_field_name", [])[:40], flush=True)
if ST == "wi":
    d = get("https://data.milwaukee.gov/api/3/action/package_list"); print("MKE", d.get("result"), flush=True)
    for q in ("vacant", "code violation", "foreclosed", "demolition", "property"):
        d = get("https://data.milwaukee.gov/api/3/action/package_search?" + urllib.parse.urlencode({"q": q, "rows": 20}))
        for p in (d.get("result") or {}).get("results", []):
            for x in p.get("resources", []): print("CKAN", q, "|", p["title"][:60], "|", x.get("format"), "|", x.get("id"), "|", (x.get("last_modified") or "")[:10], "|", x.get("url"), flush=True)
if ST == "pa":
    for host in ("data.wprdc.org", "www.opendataphilly.org"):
        for q in ("condemned", "vacant", "violations", "demolition", "unsafe", "abandoned", "tax delinquent", "city owned property", "blight"):
            d = get("https://" + host + "/api/3/action/package_search?" + urllib.parse.urlencode({"q": q, "rows": 25}))
            for p in ((d or {}).get("result") or {}).get("results", []):
                for x in p.get("resources", []): print("CKAN", host, q, "|", p["title"][:60], "|", x.get("format"), "|", x.get("id"), "|", (x.get("last_modified") or "")[:10], "|", x.get("url"), flush=True)
if ST: sys.exit()
import re
G = OUT + "/gary.zip"
for u in ("http://garycounts.org/img/Gary%20Parcel%20Survey%20data%20for%20download.zip", "https://web.archive.org/web/2023/http://garycounts.org/img/Gary%20Parcel%20Survey%20data%20for%20download.zip"):
    try:
        open(G, "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=200).read()); print("gary", u, os.path.getsize(G)); break
    except Exception as e: print("gary fail", u, e)
for t in ("Parcel_Boundaries_of_Indiana_Current", "Indiana parcels property class", "Indiana building footprints", "Lake County Indiana parcels", "Marion County parcels"):
    d = get("https://www.arcgis.com/sharing/rest/search?" + urllib.parse.urlencode({"q": t + ' type:"Feature Service"', "num": 12, "f": "json"}))
    for r in d.get("results", []): print("P", t, "|", r["title"], "|", r["owner"], "|", r.get("url"), flush=True)
