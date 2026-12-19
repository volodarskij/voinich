from pathlib import Path
import sys,re,math
from collections import Counter,defaultdict
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stage35'))
from iv import read
def events(rows):
 idx={(r.p,r.line):r for r in rows}
 for r in rows:
  for i,x in enumerate(r.words):
   if not x:continue
   a=r.words[i-1] if i and r.cuts[i-1]=='.' else ''
   if i<len(r.cuts):
    if r.cuts[i]!='.':continue
    y=r.words[i+1]
    kind='first' if not i else 'last' if i==len(r.cuts)-1 else 'mid'
   else:
    s=idx.get((r.p,r.line+1))
    if not s or s.start or r.end:continue
    y=s.words[0];kind='wrap'
   if y:yield r.q,kind,a,x,y
def interval(d):
 v=np.array(list(d.values()),float)
 rng=np.random.default_rng(39)
 b=v[rng.integers(len(v),size=(4000,len(v)))].sum(1)
 lo,hi=np.quantile(b[:,1]/b[:,0],[.025,.975])
 return f'{int(v[:,0].sum())}\t{v[:,1].sum()/v[:,0].sum():.5f}\t{lo:.5f}\t{hi:.5f}'
strength=10
def score(label,data):
 # Compare hierarchical conditional models, with identical base predictions.
 c=Counter(); n=Counter()
 for q,b,h,t in data:
  for k in (q,None):
   for j in (((),(b,h)) if b is None else ((),(b,),(b,h))):
    c[k,j,t]+=1;n[k,j]+=1
 d=defaultdict(lambda:np.zeros(2))
 for q,b,h,t in data:
  p=1/25
  for j in (((),(b,h)) if b is None else ((),(b,),(b,h))):
   old=p
   weight=strength if len(j)==2 else 10
   p=(c[None,j,t]-c[q,j,t]+weight*p)/(n[None,j]-n[q,j]+weight)
  d[q]+=[1,math.log2(p/old)]
 print(book,label,interval(d),sep='\t')
def copy(rows):
 groups=defaultdict(list)
 for r in rows:groups[r.p,r.start,r.end].append(r)
 for pos in (0,1,2,-1):
  d=defaultdict(lambda:np.zeros(2))
  for g in groups.values():
   for r in g:
    if len(r.words)<4 or not r.words[pos]:continue
    vals={s.line-r.line:int(r.words[pos]==s.words[pos]) for s in g if len(s.words)>=4 and s.words[pos] and s.line>r.line}
    if 1 in vals and len(vals)>1:
     v=vals.pop(1)
     d[r.q]+=[1,v-sum(vals.values())/len(vals)]
  print(book,'repeat'+str(pos),interval(d),sep='\t')
if __name__=="__main__": 
 print('book\ttest\tn\tgain\tlow\thigh')
 for book in ('ZL','IT'):
  rows=[r for r in read(book) if r.kind in ('P0','P1')]
  E=list(events(rows))
  for kind in ('wrap','first','mid','last','all'):
   u=[(q,a,x,y) for q,k,a,x,y in E if k==kind or kind=='all' and k!='wrap']
   def test(name,f):
    score(kind+'_'+name,[(q,*f(a,x,y)) for q,a,x,y in u if not name.startswith('lag') or a])
   test('edge',lambda a,x,y:(None,x[-1],y[0]))
   if kind in ('wrap','all','mid'):
    test('start',lambda a,x,y:(None,x[0],y[0]))
    test('suffix',lambda a,x,y:(x[-1],x[-2:],y[0]))
    test('lag',lambda a,x,y:(x[-1],a[-1],y[0]))
    test('lagword',lambda a,x,y:(x,a[-1],y[0]))
    test('lagonly',lambda a,x,y:(None,a[-1],y[0]))
    test('compound',lambda a,x,y:(y[0],x[-1],re.match('ch|sh|qo|.',y)[0]))
    test('body',lambda a,x,y:(x[-1],x[-3:-1],y[0]))
    test('inside',lambda a,x,y:((x[-1],y[0]),x[-2:-1],y[1:2]))
    for side in ('left','right'):
     score(kind+'_'+side,[(q,None,x[-1] if side=='left' else y[0],len(w)) for q,a,x,y in u for w in [y if side=='left' else x] if re.fullmatch('dai{0,3}n',w)])
  copy(rows)
