"""Look up Wikipedia pages: position and the sentences about their present state. Items look like 'en:Hashima Island'."""
import json, re, sys, time, urllib.parse, urllib.request
UA = {'User-Agent': 'VaporMapsData/1.0 (https://github.com/daniel1233210/vapormaps-data)'}
KEY = re.compile(r'abandon|derelict|ruin|demolish|disus|vacant|ghost town|restor|renovat|redevelop|reopen|closed|202[3-6]|廃|解体|заброш|снес|разруш|abandonad|ruina|demol|övergiv|autiо|autio|forlat|yıkı|terk', re.I)
def api(lang, **p):
    p.update(format='json', formatversion='2', action='query')
    u = f'https://{lang}.wikipedia.org/w/api.php?' + urllib.parse.urlencode(p)
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r: return json.load(r)
def main():
    for it in json.loads(sys.argv[1]):
        lang, t = it.split(':', 1)
        try:
            q = dict(prop='coordinates|extracts|info', explaintext='1', redirects='1')
            pg = api(lang, titles=t, **q)['query']['pages'][0]
            if pg.get('missing') or 'extract' not in pg:
                s = api(lang, list='search', srsearch=t, srlimit='1')['query']['search']
                if not s: print('WIKI', it, '| none'); continue
                pg = api(lang, titles=s[0]['title'], **q)['query']['pages'][0]
            c = (pg.get('coordinates') or [{}])[0]
            sen = re.split(r'(?<=[.!?。])\s*(?=\S)', re.sub(r'\s+', ' ', pg.get('extract', '')))
            hit = [x[:220] for x in sen if KEY.search(x)]
            print('WIKI', it, '|', pg['title'], '|', c.get('lat'), c.get('lon'), '| touched', pg.get('touched', '')[:10])
            for x in (sen[:1] + list(dict.fromkeys(hit[:2] + hit[-2:]))): print('   WIKI-', x[:170])
        except Exception as e: print('WIKI', it, '| error', e)
        time.sleep(1)
main()
