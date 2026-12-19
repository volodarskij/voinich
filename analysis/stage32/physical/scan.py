"""Use Yale image regions without edits. Export positions relative to native source pixels."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'width'))
from choose import *
D=Path(__file__).resolve().parent
import subprocess,concurrent.futures,random
def positions():
 glyphs={}
 for page in sorted({a['page'] for a in rows if a['gap']}):
  d=fol(page);glyphs[page]=defaultdict(list)
  for j,w in enumerate(d['words']):
   glyphs[page][w[0]]=[j]
  for g in d['glyphs']:glyphs[page][d['words'][g[0]][0]].append(g)
 for a in rows:
  p=a['page'];id=a['id'];w=a['right']
  if p not in glyphs or not re.match('^[yo][kt]',w):continue
  gs=glyphs[p][id][1:]
  if len(gs)<2 or gs[1][1]!=w[1] or gs[0][1]!=w[0] or not gs[0][2] or not gs[1][2]:continue
  if not set([g[3] for g in gs[:2]])<={'T1','TA'}:continue
  x,y,u,v=gs[0][2];a1,b1,c1,d1=gs[1][2];h=a['h']
  advance=a1-x
  if not (.45*h<=advance<=2.4*h and 1.65*h<=d1-b1<=5.4*h and .55*h<=v-y<=2.6*h and b1<y-.3*h and c1-a1>h and abs(d1-y)<h*2.0):continue
  # The left landmark x is conservative for an upward penstroke. Leave ample field for checking.
  x0=round(x-3.1*h);y0=round(min(b1-1.6*h,y-4.2*h));width=round(c1+2*h)-x0;height=round(max(v,d1)+1.55*h)-y0
  d=fol(p)
  if x0<=0 or y0<=0 or x0+width>=d['width'] or y0+height>=d['height']:continue
  yield dict(id=id,q=a['q'],page=p,word=w,gap=a['gap'],x=x-x0,y=y-y0,u=u-x0,v=v-y0,a=a1-x0,b=b1-y0,c=c1-x0,d=d1-y0,h=h,advance=advance,px=a['px'],url=d['service']+f'/{x0},{y0},{width},{height}/full/0/default.jpg')
def paired():
 A=list(positions());p=[x for x in A if x['gap']];m=[x for x in A if not x['gap']]
 print('eligible',len(p),len(m),'gaps',Counter(z['q'] for z in p))
 # Pair controls in order of scarcity. Word form after the second symbol unknown at matching.
 rng=random.Random(310829)
 def keys(a):return a['page'],a['word'][:2]
 counts=Counter(keys(a) for a in m)
 order=sorted(p,key=lambda a:counts[keys(a)])
 U=[]
 for a in order:
  cand=[b for b in m if keys(a)==keys(b)]
  if cand:
   cost=lambda b:abs(math.log(b['h']/a['h']))+.08*abs((b['c']-b['a'])/b['h']-(a['c']-a['a'])/a['h'])
   z=min(cand,key=cost);m.remove(z)
   U.extend([dict(a,control=z['id']),dict(z,control=a['id'])])
  else:U.append(dict(a,control=''))
 print('pairs',len(U)-len(p));rng.shuffle(U)
 for j,a in enumerate(U,1):a['card']=f'P{j:03}'
 write(D/'locals.tsv',U)
 return U
def fetch(r):
 dest=D/'cards'/(r['card']+'.jpg')
 if dest.exists() and dest.read_bytes().startswith(b'\xff\xd8'):return
 subprocess.run(['curl','-fsSL','--max-time','35','--retry','3',r['url'],'-o',str(dest)],check=True)
if __name__=='__main__':
 U=paired();(D/'cards').mkdir(exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(fetch,U))
