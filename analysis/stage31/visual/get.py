"""Blind IIIF region IDs. Never expose the words or folio numbers to the visual readers."""
from pathlib import Path
import sys
import zipfile,random,subprocess,concurrent.futures,hashlib
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from data31 import *
V=zipfile.ZipFile(B.parent/'stage30/refs/explorer.zip')
@lru_cache(None)
def fol(p):
 try:return json.loads(V.read('data/v1/folio/'+p+'.json'))
 except KeyError:return None
def valid(w):return w.count('k')+w.count('t')==1 and not re.search('p|f|c[kt]h',w)
def candidates():
 ts={r.name:r for r in read('IT',True)}
 for r in read('ZL',True):
  if r.kind!='P0' or r.name not in ts:continue
  t=ts[r.name]
  d=fol(r.p)
  if not d:continue
  for i,w in enumerate(r.words):
   if not valid(w) or r.words.count(w)>1:continue
   other=w.translate(str.maketrans('kt','tk'))
   if t.words.count(other)+t.words.count(w)!=1:continue
   if w in t.words:role='check'
   else:role='trial'
   ws=[(j,z) for j,z in enumerate(d['words']) if d['lines'][z[1]][0]==r.name and z[3]==w]
   if len(ws)!=1:continue
   j,v=ws[0]
   if v[4]!=(w if role=='check' else other):continue
   gs=[z for z in d['glyphs'] if z[0]==j and z[1] in ('k','t') and z[2]]
   if len(gs)!=1:continue
   x,y,u,vv=gs[0][2]
   midx,midy=(x+u)//2,(y+vv)//2
   a,b=midx-71,midy-75
   if not (a>0 and b>0 and a+142<=d['width'] and b+150<=d['height']):continue
   url=d['service']+f'/{a},{b},142,150/full/0/default.jpg'
   yield dict(role=role,page=r.p,row=r.name,position=i,word=w,alt=v[4],tier=gs[0][3],url=url,quire=r.q)
def build():
 rng=random.Random(31079)
 items=list(candidates());trials=[x for x in items if x['role']=='trial']
 for c in 'kt':
  pool=[x for x in items if x['role']=='check' and c in x['word']]
  trials.extend(rng.sample(pool,14))
 rng.shuffle(trials)
 for i,r in enumerate(trials):r['id']=f'A{i+1:03}'
 print(len(trials),Counter(z['role'] for z in trials),Counter(z['tier'] for z in trials))
 (D/'key.json').write_text(json.dumps(trials,indent=1)+'\n')
def get():
 A=json.loads((D/'key.json').read_text())
 dest=D/'cards';dest.mkdir(exist_ok=True)
 def download(r):
  dst=dest/(r['id']+'.jpg')
  if dst.exists() and dst.read_bytes().startswith(b'\xff\xd8'):return
  subprocess.run(['curl','-fsSL','--max-time','35','--retry','2',r['url'],'-o',str(dst)],check=True)
 with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(download,A))
if __name__=='__main__':build();get()
