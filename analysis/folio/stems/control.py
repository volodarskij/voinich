from pathlib import Path
import csv,numpy as np,re
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader(open(p),delimiter='\t'))
geom={r['locus']:float(r['x0']) for r in read(D.parents[1]/'stage30/geometry.tsv') if r['x0'].isdigit()}
for b in ['ZL','IT']:
 rows=read(D/(b+'-labels.tsv'))
 for q in ['O','S']:
  for j in [True,False]:
   rs=[r for r in rows if r['q']==q and (r['kind']=='J')==j]
   print(b,q,j,len(rs),sum(r['stem']==r['text'] for r in rs),np.mean([len(r['text']) for r in rs]),Counter(r['text'][len(r['stem']):] for r in rs).most_common(4))
 for length in ['any','EVA','units']:
  g=defaultdict(list)
  for r in rows:
   w=r['text']
   n={'any':0,'EVA':len(w),'units':len(re.findall('ckh|cth|cph|cfh|ch|sh|.',w))}[length]
   g[r['block'],n].append(r)
  a=[]
  for rs in g.values():
   J=[r for r in rs if r['kind']=='J'];O=[r for r in rs if r['kind']!='J']
   if not J or not O:continue
   def x(r):return [r['stem']==r['text'],len(r['text']),-geom.get(r['id'],np.nan)]
   a.append(np.mean([np.sign(np.subtract(x(j),x(o))) for j in J for o in O],0))
  a=np.array(a);print(length,len(a),np.nanmean(a,0)/2+.5)
  rng=np.random.default_rng(42)
  print('p sign',np.mean(rng.choice([-1,1],(50000,len(a)))@a[:,0]>=sum(a[:,0])-1e-10))
