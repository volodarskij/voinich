"""Exploratory: does a prefix shield a gallows after an interruption?"""
from test import *
from follow import MC
def main(book):
 rows=[]
 for r in read(book,True):
  if r.kind!='P0':continue
  for i,w in enumerate(r.words):
   if not w or i==0 or r.cuts[i-1] not in ('.','<->'):continue
   tag='gap' if r.cuts[i-1]=='<->' else 'mid'
   m=re.fullmatch(r'([oyds]?)([kt].*)',w)
   rows.append((r.p,w,tag,r.q,w[0] in 'kt',r.name,i+1,m[1] or '-' if m else '',m[2] if m else '',r.hand,r.lang,r.start))
 print(book)
 gaps={r[0] for r in rows if r[2]=='gap'}
 rows=[r for r in rows if r[0] in gaps]
 for tag in ('gap','mid'):
  s=[r for r in rows if r[2]==tag]
  print(tag,len(s),'paragraph first',sum(r[-1] for r in s),'raw k,t',sum(r[4] for r in s),'k,t after shielding letter',Counter(r[7] for r in s if r[7]),'initial high incl p,f',sum(r[1][0] in 'kptf' for r in s))
  print('inside paragraph only',sum(not z[-1] for z in s),'k,t',sum(not z[-1] and z[4] for z in s))
 for variant in ('any','prefix','same-tail','same-quire-tail','same-row','same-page-first','same-page-mid'):
  v=[r for r in rows if r[7]] if variant in ('prefix','same-tail','same-quire-tail') else rows
  if variant=='same-page-first':v=[r for r in v if r[-1]]
  if variant=='same-page-mid':v=[r for r in v if not r[-1]]
  groups=defaultdict(list)
  for i,r in enumerate(v):
   k=r[5] if variant=='same-row' else (r[3],r[9],r[10],r[8]) if variant=='same-quire-tail' else (r[0],r[8]) if variant=='same-tail' else r[0]
   groups[k].append(i)
  obs=sum(z[2]=='gap' and z[4] for z in v)
  rng=np.random.default_rng(3113)
  z=np.zeros(19999,int);mv=0
  for g in groups.values():
   t=sum(v[i][4] for i in g);n=sum(v[i][2]=='gap' for i in g)
   if t and n:
    z+=rng.hypergeometric(t,len(g)-t,n,len(z))
    if n<len(g) and t<len(g):mv+=1
  print(variant,'test gaps',sum(r[2]=='gap' for r in v),'obs',obs,'mean',round(z.mean(),3),'p lower',round((1+sum(z<=obs))/20000,6),'variable groups',mv)
 with (D/(book+'_restart.tsv')).open('w') as f:
  print('row','pos','form','prefix','rest','same_elsewhere_without_prefix',sep='\t',file=f)
  for z in rows:
   if z[2]=='gap' and z[7]:
    print(z[5],z[6],z[1],z[7],z[8],sum(t[0]==z[0] and t[1]==z[8] and t[2]=='mid' for t in rows),sep='\t',file=f)
if __name__=='__main__':
 for b in FILES:main(b)
