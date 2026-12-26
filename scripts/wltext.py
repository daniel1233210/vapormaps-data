"""For the Wikipedia pages found by wplang.py: the sentences that say what is left today. Usage: wltext.py <folder with wl_*.json.gz> <outdir>"""
import glob, gzip, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
IN, OUT = sys.argv[1:3]; PRE = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else "wl"; os.makedirs(OUT, exist_ok=True)
K = re.compile(r"ruin|ru[ií]n|abandon|deshabit|despobl|despobo|desocup|derru|derel|en pie|en pé|dempeus|restos|restes|vestig|semiderru|enfonsad|deshabitat|rovin|disabitat|spopolat|crollat|resti\b|décombre|vestige|inhabit|verfall|ruine|verlassen|leer|unbewohnt|opuszcz|ruiny|zburz|wyludn|zanikl|zřícen|zbořen|trosk|основ|руин|развалин|заброш|не существ|нежил|покинут|разруш|занедб|зруйн|руїн|покинут|övergiv|ruin|öde|avfolk|forlatt|fraflytt|raunio|autio|rom\b|elhagyat|elnéptelen|romok|lakatlan|napušt|ruševin|bez stanovnika|nema stanovnika|εγκαταλε|ερείπ|נטוש|הרוס|חורבות|廃墟|廃村|廃|無人|廢|荒|废|폐|terk|harabe|metruk|hustu|hutsik|aurri|verlaten|ruïne|spookdorp|demol|desapare|desmantel|deterior|museo|restaur|rehabilit|reconstru|submerg|sumerg|embals|embass|habitantes|población|abitanti|Einwohner", re.I)
def get(lang, q):
    for i in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(f"https://{lang}.wikipedia.org/w/api.php?format=json&formatversion=2&maxlag=5&" + q, headers={"User-Agent": "vapormaps-import/1.0 (https://vapormaps.vercel.app)"}), timeout=90).read())
        except Exception as e: print("retry", lang, e, flush=True); time.sleep(8 * (i + 1))
    return {}
def one(f):
    lang = re.search(PRE + r"_(\w+)\.json", f)[1]; X = json.load(gzip.open(f)); by = {x["n"]: x for x in X}; T = list(by); o = {}
    for i in range(0, len(T), 40):
        d = get(lang, "action=query&prop=revisions&rvslots=main&rvprop=content&titles=" + urllib.parse.quote("|".join(T[i:i + 40])))
        for p in d.get("query", {}).get("pages", []):
            try: t = p["revisions"][0]["slots"]["main"]["content"]
            except Exception: continue
            x = re.sub(r"<ref[^>/]*/>|<ref.*?</ref>|<!--.*?-->|\[\[(?:File|Image|Archivo|Ficheiro|Fitxer|Fichier|Datei|Plik|Файл|Fil|Tiedosto|Bestand|Kép|Soubor|Datoteka|Fitxategi):.*?\]\]\n", "", t, flags=re.S | re.I)
            for _ in range(5): x = re.sub(r"\{\{[^{}]*\}\}|\{\|[^{}]*\|\}", "", x)
            x = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", x).replace("'''", "").replace("''", ""); x = re.sub(r"=+[^=\n]+=+", ". ", x); x = re.sub(r"\s+", " ", x).strip()
            o[p["title"]] = {"len": len(x), "s": [s[:260] for s in re.split(r"(?<=[.!?。]) ?(?=\S)", x) if len(s) > 25 and K.search(s)][:9]}
    with gzip.open(f"{OUT}/{PRE}t_{lang}.json.gz", "wt") as g: json.dump(o, g, ensure_ascii=False)
    print(lang, len(T), len(o), flush=True)
with ThreadPoolExecutor(5) as ex: list(ex.map(one, sorted(glob.glob(IN + "/" + PRE + "_*.json.gz"))))
