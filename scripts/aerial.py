"""Contact sheets of recent US government aerial photos (USGS NAIP, public domain), of every large building that OpenStreetMap tags as abandoned or in ruins in one country/state file. Usage: aerial.py <country/big file> <part> <parts>"""
import io,json,math,os,sys,time,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont

P=[]
for x in sorted(json.load(open(sys.argv[1])),key=lambda x:-x['m2']):
    t=x['tags']; k=' '.join(f'{a}={v}' for a,v in t.items())
    if any(w in k for w in ('fast_food','restaurant','building=house','building=apartments')): continue
    if any(math.hypot((p[1]-x['la'])*111320,(p[2]-x['lo'])*83000)<(60 if t.get('name') else 180) for p in P): continue
    P.append([x['r'].replace('way/','w').replace('relation/','r'),x['la'],x['lo'],120 if x['m2']>9000 else 65])
K=int(sys.argv[2]) if len(sys.argv)>2 else 0; Z=int(sys.argv[3]) if len(sys.argv)>3 else 1; P=P[K*12*math.ceil(len(P)/12/Z):(K+1)*12*math.ceil(len(P)/12/Z)]; os.makedirs('out',exist_ok=True)
B='https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/'
def get(u):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'vapormaps-check/1.0'}),timeout=90).read()
        except Exception as e: err=e; time.sleep(4*(i+1))
    print('fail',err); return None
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',20); S=440
def chip(p):
    i,la,lo,h=p; dy=h/111320; dx=dy/math.cos(math.radians(la)); im=None; d=''
    q=get(B+'query?'+urllib.parse.urlencode(dict(geometry=f'{lo},{la}',geometryType='esriGeometryPoint',inSR=4326,spatialRel='esriSpatialRelIntersects',where='1=1',outFields='*',returnGeometry='false',f='json')))
    ids=[]
    try:
        A=[x['attributes'] for x in json.loads(q)['features']]
        k=[c for c in A[0] if 'date' in c.lower() and 'acq' in c.lower()] or [c for c in A[0] if 'year' in c.lower()]
        A=[a for a in A if a.get(k[0])]; A.sort(key=lambda a:a[k[0]]); v=A[-1][k[0]]; ids=[a['OBJECTID'] for a in A if a[k[0]]==v]
        d=time.strftime('%Y-%m',time.gmtime(v/1000)) if isinstance(v,(int,float)) and v>1e10 else str(v)
    except Exception as e: print(i,'date?',e,(q or b'')[:200])
    par=dict(bbox=f'{lo-dx},{la-dy},{lo+dx},{la+dy}',bboxSR=4326,imageSR=3857,size=f'{S},{S}',format='jpg',bandIds='0,1,2',f='image')
    if ids: par['mosaicRule']=json.dumps(dict(mosaicMethod='esriMosaicLockRaster',lockRasterIds=ids))
    r=get(B+'exportImage?'+urllib.parse.urlencode(par))
    try: im=Image.open(io.BytesIO(r)).convert('RGB')
    except Exception: im=Image.new('RGB',(S,S),'gray'); print(i,'no image',(r or b'')[:200])
    g=ImageDraw.Draw(im); c=S//2
    g.line([c-14,c,c-5,c],fill='red',width=2); g.line([c+5,c,c+14,c],fill='red',width=2); g.line([c,c-14,c,c-5],fill='red',width=2); g.line([c,c+5,c,c+14],fill='red',width=2)
    t=f'{i}  {d}  {2*h}m'; w=g.textlength(t,font=f); g.rectangle([0,0,w+8,26],fill='black'); g.text((4,2),t,fill='yellow',font=f); return im
with ThreadPoolExecutor(6) as ex:
    for n in range(0,len(P),12):
        s=Image.new('RGB',(4*S+9,3*S+6),'white')
        for j,im in enumerate(ex.map(chip,P[n:n+12])): s.paste(im,((j%4)*(S+3),(j//4)*(S+3)))
        s.save(f'out/{os.path.basename(sys.argv[1])[:-5]}_{K}_{n//12+1:02d}.jpg',quality=85); print(n+12,'done',flush=True)
