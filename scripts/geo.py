import json,sys,time,urllib.parse,urllib.request
out=[]
for q in json.loads(sys.argv[1]):
    u="https://nominatim.openstreetmap.org/search?"+urllib.parse.urlencode({"q":q,"format":"jsonv2","limit":3})
    try: r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"vapormaps-import/1.0"}),timeout=30))
    except Exception as e: r=[]; print(q,e)
    for x in r: print("GEO",q,"|",x["lat"],x["lon"],x["category"],x["type"],x["display_name"][:90],flush=True)
    if not r: print("GEO",q,"| none",flush=True)
    time.sleep(1.5)
