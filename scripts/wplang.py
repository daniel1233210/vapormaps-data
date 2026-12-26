"""Wikipedia articles in every language about ghost towns and abandoned buildings: title, coordinates, first sentence and the sentences that say what is left. Follows the language links of the English categories. Usage: wplang.py <outdir> <config with "wplang": {"cats": [English categories], "langs": [..], "cap": N}>"""
import gzip, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); C = json.load(open("scripts/config/" + sys.argv[2]))["wplang"]; T0 = time.time()
def get(lang, q):
    for i in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(f"https://{lang}.wikipedia.org/w/api.php?format=json&formatversion=2&maxlag=5&" + q, headers={"User-Agent": "vapormaps-import/1.0 (https://vapormaps.vercel.app)"}), timeout=90).read())
        except Exception as e: print("retry", lang, q[:60], e, flush=True); time.sleep(8 * (i + 1))
    return {}
roots = {}
for i in range(0, len(C.get("cats", [])), 40):
    cont = ""
    while True:
        d = get("en", "action=query&prop=langlinks&lllimit=max&titles=" + urllib.parse.quote("|".join("Category:" + c for c in C.get("cats", [])[i:i + 40])) + cont)
        for p in d.get("query", {}).get("pages", []):
            for l in p.get("langlinks", []): roots.setdefault(l["lang"], set()).add(l["title"])
        if "continue" not in d: break
        cont = "&llcontinue=" + urllib.parse.quote(d["continue"]["llcontinue"])
for k, v in C.get("roots", {}).items(): roots.setdefault(k, set()).update(v)
print({k: len(v) for k, v in roots.items()}, flush=True)
def one(lang):
    pages, seen, todo = {}, set(), [(r, 0) for r in sorted(roots.get(lang, []))]
    while todo and len(pages) < C.get("cap", 5000):
        c, dep = todo.pop(0)
        if c in seen: continue
        seen.add(c); cont = ""
        while True:
            d = get(lang, "action=query&list=categorymembers&cmlimit=500&cmtype=page|subcat&cmtitle=" + urllib.parse.quote(c) + cont)
            for m in d.get("query", {}).get("categorymembers", []):
                if m["ns"] == 14:
                    if dep < 4: todo.append((m["title"], dep + 1))
                elif m["ns"] == 0: pages.setdefault(m["pageid"], (m["title"], c))
            if "continue" not in d: break
            cont = "&cmcontinue=" + urllib.parse.quote(d["continue"]["cmcontinue"])
    ids, o = list(pages), []
    for i in range(0, len(ids), 50):
        for k in range(i, min(i + 50, len(ids)), 20):
            d = get(lang, "action=query&prop=coordinates|pageprops|extracts|langlinks&lllang=en&lllimit=max&ppprop=wikibase_item&coprimary=primary&colimit=max&exintro=1&explaintext=1&exlimit=20&pageids=" + "|".join(map(str, ids[k:min(k + 20, i + 50)])))
            for p in d.get("query", {}).get("pages", []):
                co = (p.get("coordinates") or [{}])[0]
                if "lat" in co: o.append({"n": p["title"], "c": pages[p["pageid"]][1].split(":", 1)[-1], "la": round(co["lat"], 5), "lo": round(co["lon"], 5), "q": p.get("pageprops", {}).get("wikibase_item"), "en": (p.get("langlinks") or [{}])[0].get("title"), "i": (p.get("extract") or "")[:500]})
    with gzip.open(f"{OUT}/{C.get('pre', 'wl')}_{lang}.json.gz", "wt") as f: json.dump(o, f, ensure_ascii=False)
    print(lang, "cats", len(seen), "pages", len(ids), "with place", len(o), round(time.time() - T0), "s", flush=True)
with ThreadPoolExecutor(6) as ex: list(ex.map(one, [l for l in roots if not C.get("langs") or l in C["langs"]]))
