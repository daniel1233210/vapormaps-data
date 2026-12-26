"""Wikipedia articles in category trees (ghost towns, ruins ...) of every US state: title, coordinates and the sentences that say what is left. Usage: wpcat.py <outdir> <config with "wpcat": {name: [root categories]}>"""
import gzip, json, os, re, sys, time, urllib.parse, urllib.request
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); C = json.load(open("scripts/config/" + sys.argv[2])).get("wpcat", {}); API = "https://en.wikipedia.org/w/api.php?format=json&formatversion=2&"
def get(q):
    for i in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(API + q, headers={"User-Agent": "vapormaps-import/1.0 (https://vapormaps.vercel.app)"}), timeout=90).read())
        except Exception as e: print("retry", q[:80], e, flush=True); time.sleep(10 * (i + 1))
    return {}
K = re.compile(r"remain|ruin|foundation|standing|stands\b|still |left\b|today|now\b|exist|visible|remnant|abandon|vacant|deserted|cemetery|demolish|razed|submerge|inundat|reservoir|preserved|museum|private|reservation|trib|population|resident|building|derelict|closed|empty|restor", re.I)
for name, roots in C.items():
    pages, seen, todo = {}, set(), [(r, 0) for r in roots]
    while todo:
        c, dep = todo.pop()
        if c in seen: continue
        seen.add(c); cont = ""
        while True:
            d = get("action=query&list=categorymembers&cmlimit=500&cmtype=page|subcat&cmtitle=" + urllib.parse.quote(c) + cont)
            for m in d.get("query", {}).get("categorymembers", []):
                if m["ns"] == 14:
                    if dep < 5 and not re.search(r"(?i)populated places established|films|songs|history of|in the United States|Holocaust|genocide", m["title"]): todo.append((m["title"], dep + 1))
                elif m["ns"] == 0: pages.setdefault(m["pageid"], (m["title"], c))
            if "continue" not in d: break
            cont = "&cmcontinue=" + urllib.parse.quote(d["continue"]["cmcontinue"])
    ids, o = list(pages), []; print(name, "cats", len(seen), "pages", len(ids), flush=True)
    for i in range(0, len(ids), 50):
        d = get("action=query&prop=coordinates|revisions&coprimary=primary&colimit=max&rvslots=main&rvprop=content&pageids=" + "|".join(map(str, ids[i:i + 50])))
        for p in d.get("query", {}).get("pages", []):
            co = (p.get("coordinates") or [{}])[0]
            if "lat" not in co: continue
            t = p["revisions"][0]["slots"]["main"]["content"]; pop = re.search(r"\|\s*population_total\s*=\s*([\d,]+)", t); x = re.sub(r"<ref[^>/]*/>|<ref.*?</ref>|<!--.*?-->|\[\[(?:File|Image):.*?\]\]\n|\[\[Category:[^\]]*\]\]", "", t, flags=re.S)
            for _ in range(5): x = re.sub(r"\{\{[^{}]*\}\}", "", x)
            x = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", x).replace("'''", "").replace("''", ""); x = re.split(r"==\s*(?:See also|References|External links|Further reading|Notes)", x)[0]; x = re.sub(r"=+[^=]+=+|\s+", " ", x).strip()
            S = re.split(r"(?<=[.!?]) (?=[A-Z\"])", x)
            o.append({"n": p["title"], "c": pages[p["pageid"]][1][9:], "la": round(co["lat"], 5), "lo": round(co["lon"], 5), "pop": pop[1] if pop else "", "len": len(x), "i": S[0][:260] if S else "", "s": [y[:300] for y in S[1:] if K.search(y)][-12:]})
    with gzip.open(f"{OUT}/gt_{name}.json.gz", "wt") as f: json.dump(o, f, ensure_ascii=False)
    print(name, "ids", len(o), flush=True)
