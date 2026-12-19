from source import *
from dataclasses import dataclass
from itertools import combinations
from statistics import mean
import numpy as np,random
D=B/'cloze'
@dataclass
class Spot:
 p:str
 q:str
 line:int
 first:bool
 j:int
 w:str
 ctx:tuple
 @property
 def loc(self):return f'{self.p}.{self.line}.w{self.j+1}'
def slots(book,join):
 return [Spot(r.p,r.q,r.line,r.start,j,w,tuple(r.words[j+1:j+4]))
  for r in read(book,join)if r.kind in ('P0','P1')
  for j,w in enumerate(r.words[:-3]) if w and all(r.words[j+1:j+4])]
def tokens(ctx):
 for i,t in enumerate(ctx):
  yield 3*i,t,2/(2**i)
  yield 3*i+1,t[:2],1/(2**i)
  yield 3*i+2,t[-1],1/(2**i)
class Bank:
 def __init__(self,v):
  self.c=Counter()
  for a in v:
   if not a.j:continue
   for q in (a.q,'*'):
    self.c[q]+=1;self.c[q,a.w]+=1
    self.c[q,'E',a.w[-1]]+=1
    self.c[q,'R',a.ctx[0][0]]+=1
    self.c[q,'B',a.w[-1],a.ctx[0][0]]+=1
    for i,k,f in tokens(a.ctx):
     self.c[q,i,k]+=1
     self.c[q,i,k,a.w]+=1
 def n(self,q,*k):return self.c[('*',)+k]-self.c[(q,)+k]
 def score(self,w,b):
  f=lambda *k:self.n(b.q,*k)
  n=self.c['*']-self.c[b.q]
  def log(x,y,xy):
   return math.log((xy*n+10*y)/((x+10)*y)) if x and y else 0
  l,r=w[-1],b.ctx[0][0]
  edge=log(f('E',l),f('R',r),f('B',l,r))
  x=f(w)
  vals=[weight*log(x,f(i,k),f(i,k,w))for i,k,weight in tokens(b.ctx)]
  return np.array([sum(vals),edge,sum(vals[:3]),sum(vals[3:]),sum(vals[::3])])
def pick(v):
 rng=random.Random(37052);g=defaultdict(list)
 for r in v:
  if r.j and len(r.w)>=3:g[r.p,r.line].append(r)
 return [rng.choice(ls)for ls in g.values()]
def sign(vals):
 x=np.array([v for v in vals if abs(v)>1e-10]);mass=np.array([0.])
 for v in x:mass=np.concatenate([mass+v,mass-v])
 return np.mean(mass>=sum(x)-1.e-10)
methods=['all','edge','first','far','words']
def pairs(book,bank,sel):
 by=defaultdict(list)
 for r in sel:by[r.p].append(r)
 counts=[];detail=[];summary=[]
 for p,ls in by.items():
  if len(ls)<2:continue
  # Pair only across rows. The model never learns from its own quire.
  scores=np.array([[bank.score(x.w,y)for y in ls]for x in ls])
  i,j=np.array([(i,j)for i,j in combinations(range(len(ls)),2)if ls[i].w!=ls[j].w],dtype=int).reshape(-1,2).T
  if not len(i):continue
  delta=scores[i,i]+scores[j,j]-scores[i,j]-scores[j,i]
  wins=(delta>1e-10)+.5*(np.abs(delta)<=1.e-10)
  hard=np.array([ls[a].w[-2:]==ls[b].w[-2:]for a,b in zip(i,j)])
  known=np.array([bank.n(ls[a].q,ls[a].w)>1 and bank.n(ls[b].q,ls[b].w)>1 for a,b in zip(i,j)])
  for tag,k in [('ordinary',np.ones(len(i),bool)),('suffix',hard),('known',known),('hard_known',known&hard)]:
   if not np.any(k):continue
   counts.append(dict(book=book,set=tag,q=ls[0].q,page=p,n=int(k.sum()),ties=int((wins[k,0]==.5).sum()),**{m:float(v)for m,v in zip(methods,wins[k].mean(axis=0))}))
  for h,(a,b)in enumerate(zip(i,j)):
   x,y=ls[a],ls[b]
   detail.append(dict(book=book,q=x.q,page=p,first=x.loc,word=x.w,ctx=' '.join(x.ctx),second=y.loc,other=y.w,next=' '.join(y.ctx),same2=int(hard[h]),known=int(known[h]),score=round(delta[h,0],6),edge=round(delta[h,1],6),acc=wins[h,0]))
 for tag in ('ordinary','suffix','known','hard_known'):
  rows=[r for r in counts if r['set']==tag]
  for m in methods:
   blocks=Counter()
   for r in rows:blocks[r['q']]+=r[m]-.5
   summary.append(dict(book=book,set=tag,method=m,pages=len(rows),q=len(blocks),n=sum(r['n']for r in rows),ties=sum(r['ties']for r in rows) if m=='all' else '',acc=round(mean(r[m]for r in rows),6),wins=sum(v>1.e-10 for v in blocks.values()),p=round(sign(blocks.values()),7)))
 return summary,counts,detail
def options(book,bank,v,strict=0):
 rows=[];report=[]
 for a in v:
  if a.j:
   target='extend' if a.w[0]in 'kt' else 'plain'
   tail=a.w[1:] if target=='extend' else a.w
  elif a.first and a.w[0]in 'pfkt':
   target='test' if a.w[0]in 'pf' else 'ktlead';tail=a.w[1:]
  else:continue
  if len(tail)<3:continue
  x,y,z=[bank.n(a.q,w)for w in (tail,'k'+tail,'t'+tail)]
  if min(x,max(y,z))<2:continue
  if strict:
   y,z=[n if n>=strict else 0 for n in (y,z)]
   if x<strict or not y+z:continue
   if target in ('extend','ktlead') and not (y if a.w[0]=='k' else z):continue
  new=bank.score(tail,a)-(y*bank.score('k'+tail,a)+z*bank.score('t'+tail,a))/(y+z)
  rows.append(dict(book=book,target=target,loc=a.loc,page=a.p,q=a.q,obs=a.w,tail=tail,ctx=' '.join(a.ctx),n=x,nk=y,nt=z,**{m:round(v,9)for m,v in zip(methods,new)}))
 for cutoff in ([strict] if strict else [2,5]):
  for m in ['all','words','first','far']:
   pp={}
   for t in ['plain','extend','test','ktlead']:
    rt=[r for r in rows if r['target']==t and min(r['n'],max(r['nk'],r['nt']))>=cutoff]
    cells=defaultdict(list)
    for r in rt:cells[r['tail']].append(1 if r[m]>0 else 0 if r[m]<0 else .5)
    pp[t]=cells
    report.append(dict(book=book,minimum=cutoff,method=m,test=t,n=len(rt),types=len(cells),score=round(mean(x for ls in cells.values()for x in ls),6)if rt else ''))
   for y in ['extend','test','ktlead']:
    tails=sorted(set(pp[y])&set(pp['plain']))
    diffs=[(1+mean(pp['plain'][w])-mean(pp[y][w]))/2 for w in tails]
    report.append(dict(book=book,minimum=cutoff,method=m,test='plain_vs_'+y,n=sum(len(pp[y][w])+len(pp['plain'][w])for w in tails),types=len(tails),score=round(mean(diffs),6)if diffs else ''))
 return report,rows
def main():
 data=[]
 for ed,join in [('ZL',False),('IT',False),('ZL',True)]:
  v=slots(ed,join);bank=Bank(v);book='join' if join else ed
  rows=pick(v);print(book,len(v),len(rows),flush=True)
  data.append(pairs(book,bank,rows)+options(book,bank,v))
 for key,r in zip(('summary','pages','pairs','readout','options'),zip(*data)):write(D/(key+'.tsv'),sum(r,[]))
if __name__=='__main__':main()
