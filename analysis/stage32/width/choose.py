from measure import *
rows=[{**a,**{k:int(a[k]) for k in ['line','pos','px','x0','x1','both','gap','para','nword']},**{k:float(a[k]) for k in ['width','h','y']}} for a in load(D/'sites.tsv')]
indexes={a['id']:a for a in rows}
def select(cols=('q','hand','lang','ill'),both=1,c=.2,r=1.35,weight=0):
 items=defaultdict(list)
 for a in rows:
  if a['both']>=both:items[tuple(a[k] for k in cols)].append(a)
 found=[]
 for k,s in sorted(items.items()):
  G=sorted((x for x in s if x['gap']),key=lambda z:z['width'])
  H=sorted((x for x in s if not x['gap']),key=lambda z:z['width'])
  # Lexicographic monotone sequence alignment: maximum pair count, then minimum cost.
  V=[(0,0.,())]*(len(H)+1)
  for a in G:
   U=[(0,0.,())]
   for j,b in enumerate(H):
    best=max(U[-1],V[j+1])
    d=abs(math.log(a['width']/b['width']));e=abs(math.log(a['px']/b['px']))
    if d<=math.log(1+c) and e<=math.log(r) and (a['page']!=b['page'] or a['line']!=b['line'] or abs(a['pos']-b['pos'])>1):
     v=V[j]
     cost=d+.25*e+weight*(a['left'][-1]!=b['left'][-1])
     best=max(best,(v[0]+1,v[1]-cost,v[2]+((a['id'],b['id']),)))
    U.append(best)
   V=U
  found.extend(V[-1][2])
 return found
if __name__=='__main__':
 for group in [('page',),('q','hand','lang','ill'),('q','hand','lang'),('hand','lang','ill')]:
  for both in [1,0]:
   for c in [.2,.33]:
    matched=select(group,both,c)
    print(group,both,c,len(matched),Counter(indexes[x]['q'] for x,y in matched))
