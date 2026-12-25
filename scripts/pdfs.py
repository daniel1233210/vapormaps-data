"""Download public government PDFs and save their text. Usage: pdfs.py <out dir> <config file in scripts/config: {name: url}>"""
import json,os,subprocess,sys,urllib.request
O,C=sys.argv[1],json.load(open('scripts/config/'+sys.argv[2])); os.makedirs(O,exist_ok=True)
for n,u in C.items():
    try:
        d=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 vapormaps-data/1.0'}),timeout=90).read(); open('/tmp/x.pdf','wb').write(d)
        subprocess.run(['pdftotext','-layout','/tmp/x.pdf',f'{O}/pdf_{n}.txt'],check=True); print(n,len(d),os.path.getsize(f'{O}/pdf_{n}.txt'))
    except Exception as e: print(n,'ERROR',repr(e)[:200])
