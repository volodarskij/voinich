from pathlib import Path
import numpy as np,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write,load,FILES
from collections import defaultdict
both=[]
for book in FILES:
 rows=[r for r in load(D/(book+'-tokens.tsv')) if int(r['keep_unexpected'])]
 lines={r.name:r for r in read(book) if r.kind=='P0'}
 grouped=defaultdict(list)
 for i,r in enumerate(rows):
  name,j=r['id'].split('.w');l=lines[name];j=int(j)-1
  seg=sum(c!='.' for c in l.cuts[:j])+l.words[:j].count('')
  for k,key in enumerate([r['page'],(r['page'],j==0,j==len(l.words)-1),(name,seg)]):grouped[k,key].append(i)
 a=np.array([i for (k,key),g in grouped.items() if k==2 for i in g[:-1]])
 V=np.unique([r['word'] for r in rows],return_inverse=True)[1]
 Q=np.unique([r['q'] for r in rows],return_inverse=True)[1]
 n=len(rows);rng=np.random.default_rng(42)
 print(book,len(a))
 for k in range(3):
  S=np.tile(V,(2000,1))
  for (j,key),g in grouped.items():
   if k==j and len(g)>1:S[1:,g]=rng.permuted(S[1:,g],axis=1)
  def score(x):
   h=np.unique((x[a]*n+x[a+1])*32+Q[a])//32
   return len(np.unique(h[1:][h[1:]==h[:-1]]))
  sc=np.array([score(x) for x in S])
  print(k,sc[0],sc[1:].mean(),np.quantile(sc[1:],[.025,.975]),np.mean(sc>=sc[0]))
 ph=[r for r in load(D/(book+'-unexpected-phrases.tsv')) if r['type']=='pair']
 assert len({r['text'] for r in ph})==sc[0]
 both.append(ph)
same=set(r['text'] for r in both[0])&set(r['text'] for r in both[1])
write(D/'common.tsv',[dict(text=t,**{b:' / '.join(r['id'] for r in a if r['text']==t) for b,a in zip(FILES,both)}) for t in sorted(same)])
