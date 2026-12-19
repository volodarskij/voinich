from catalog import *
import subprocess
for b in FILES:
 rows=list(windows(b,1));v={t:i for i,t in enumerate(sorted({t for z in rows for t in z[:4]}))}
 text=''.join(' '.join(str(v[t]) for t in z[:4])+'\n' for z in rows)
 x=np.fromstring(subprocess.check_output(['/tmp/v408_frames'],input=text,text=True),sep=' ').reshape(-1,3)
 for name,y in zip(['frames','repeat','both'],x.T):print(b,name,y[0],y[1:].mean(),np.quantile(y[1:],[.025,.975]),np.mean(y>=y[0]),flush=True)
 g=defaultdict(set)
 for r in load(D/(b+'-changes.tsv')):
  if ' ' not in r['a']+r['b']:g[tuple(sorted([r['a'],r['b']]))].add((r['left'],r['right']))
 out=[]
 for (a,c),s in g.items():
  if len(s)<2:continue
  new=any(l!=x and r!=y for (l,r),(x,y) in itertools.combinations(s,2))
  out.append(dict(a=a,b=c,n=len(s),both=int(new),frames=' | '.join(l+' _ '+r for l,r in sorted(s))))
 assert len(out)==x[0,1] and sum(r['both'] for r in out)==x[0,2]
 write(D/(b+'-pairs.tsv'),sorted(out,key=lambda r:-r['n']))
