from test import *
from follow import MC
def main(book):
 rows=[]
 for r in read(book,True):
  if r.kind!='P0':continue
  for i,w in enumerate(r.words):
   if not w.startswith(('t','k')) or (i==0 and r.start):continue
   role='line' if i==0 else {'<->':'gap','.':'mid'}.get(r.cuts[i-1])
   if role:rows.append((r.p,w[1:],role,r.q,w[0]=='t',r.name,i+1,w))
 pages={r[0] for r in rows if r[2]=='gap'}
 rows=[r for r in rows if r[0] in pages]
 with (D/(book+'_gap.tsv')).open('w') as f:
  print('page','tail','position','quire','t','locus','index','form',sep='\t',file=f)
  for r in rows:print(*r,sep='\t',file=f)
 print(book,'pages',len(pages),'quires',len({r[3] for r in rows}),'t and k',Counter((r[2],r[4]) for r in rows))
 if not rows:return
 for base in ('mid','line'):
  for mask in (False,True):
   s=[r for r in rows if r[2] in ('gap',base)]
   g=defaultdict(list)
   for i,z in enumerate(s):g[z[0],z[1] if mask else ''].append(i)
   mixed=sum(len(set(s[i][2] for i in v))>1 and len(set(s[i][4] for i in v))>1 for v in g.values())
   idx=[j for j,z in enumerate(s) if z[2]=='gap']
   x=MC(g,s,n=9999);v=(x[:,idx]>0).sum(1)
   print(base,'tail control',mask,'mixed',mixed,'gap t',v[0],'expected',v[1:].mean(),'sd',round(v[1:].std(),3),'p',np.mean(v>=v[0]) if base=='mid' else np.mean(v<=v[0]))
if __name__=='__main__':
 for b in FILES:main(b)
