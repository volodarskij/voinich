import csv, sys, collections as c
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
import iv

def assign(a):
 # Hungarian algorithm on negative similarity
 n=len(a)
 u=np.zeros(n+1); v=u.copy()
 p=np.zeros(n+1,int); way=p.copy()
 for i in range(1,n+1):
  p[0]=i; j=0
  used=np.zeros(n+1,bool); d=np.full(n+1,np.inf)
  while p[j]:
   used[j]=True; d[j]=np.inf
   cost=-a[p[j]-1]-u[p[j]]-v[1:]
   better=(cost<d[1:])&~used[1:]
   d[1:][better]=cost[better]; way[1:][better]=j
   k=np.argmin(d); h=d[k]
   u[p[used]]+=h; v[used]-=h; d[~used]-=h
   j=k
  while j:
   k=way[j]; p[j]=p[k]; j=k
 return np.argsort(p[1:])

def pairs(a):
 # Undirected greedy matching, then improve by exchanging two edges
 n=len(a); mate=np.full(n,-1)
 for e in np.argsort(-a.ravel()):
  i,j=divmod(e,n)
  if i!=j and mate[i]==mate[j]==-1:mate[i]=j;mate[j]=i
 while True:
  w=a[np.arange(n),mate]
  gain=a+a[np.ix_(mate,mate)]-w[:,None]-w
  gain[np.arange(n),mate]=0; np.fill_diagonal(gain,0)
  if gain.max()<1e-10:return mate
  i,j=divmod(gain.argmax(),n); k,l=mate[i],mate[j]
  mate[[i,j,k,l]]=[j,i,l,k]

def grams(t):
 t='^'+t+'$'
 return [t[i:i+2] for i in range(len(t)-1)]
def matrix(words,fn):
 rows=[c.Counter(g for t in w for g in fn(t)) for w in words]
 cols=sorted(set().union(*rows))
 x=np.array([[r[k] for k in cols] for r in rows],float)
 return np.sqrt(x/x.sum(1,keepdims=True)),cols

def exclusive(words):
 counts=list(map(c.Counter,words))
 cache={t:c.Counter(grams(t)) for w in words for t in w}
 full=[c.Counter(g for t in w for g in grams(t)) for w in words]
 a=np.zeros((len(words),)*2)
 for i,x in enumerate(counts):
  for j,y in enumerate(counts[:i]):
   l,r=full[i].copy(),full[j].copy()
   for t in x.keys()&y.keys():
    for g,k in cache[t].items():l[g]-=x[t]*k;r[g]-=y[t]*k
   a[i,j]=a[j,i]=sum((l[g]*r[g])**.5 for g in l.keys()&r.keys())/max(1,l.total()*r.total())**.5
 return a

def run(book):
 rng=np.random.default_rng(408)
 meta={r['page']:tuple(r[k] for k in ('quire','language','hand','illustration')) for r in csv.DictReader(open(D.parent/(book+'.tsv')),delimiter='\t') if r['paired']=='1'}
 data=c.defaultdict(list); inner=c.defaultdict(list)
 for r in iv.read(book):
  if r.kind=="P0" and r.p in meta:inner[r.p].extend(filter(bool,r.words[1:-1]));data[r.p].extend(filter(bool,r.words))
 labels=rng.permutation(sorted(meta))
 words=[data[p] for p in labels]
 L,R=[np.array([i for i,p in enumerate(labels) if p.endswith(s)]) for s in 'rv']
 n=len(L)
 truth=np.array([list(labels[R]).index(p[:-1]+'v') for p in labels[L]])
 groups=c.defaultdict(list)
 for i,p in enumerate(labels[L]):groups[meta[p]].append(i)
 gs=[np.array(g) for g in groups.values() if len(g)>1]
 P=np.tile(np.arange(n),(10000,1))
 for g in gs:P[1:,g]=g[rng.random((9999,len(g))).argsort(1)]
 print(book,n,len(gs),sum(map(len,gs)))
 X,cols=matrix(words,grams)
 I,ic=matrix([inner[p] for p in labels],list)
 J,_=matrix([inner[p] for p in labels],grams)
 W,_=matrix(words,lambda t:[t])
 C,_=matrix(words,list)
 out=open(D/(book+'-pairs.tsv'),'w')
 print('model','page','assigned_v','rank_true','unknown_side_match',sep='\t',file=out)
 for name,a in [('words',W@W.T),('letters',C@C.T),('grams',X@X.T),('mixed',(W@W.T+X@X.T)/2),("inner",J@J.T),("exclusive",exclusive(words))]:
  b=a[np.ix_(L,R)]
  h=assign(b); m=pairs(a)
  assert np.all(m[m]==np.arange(2*n)) and np.all(m!=np.arange(2*n))
  rank=1+(b>b[np.arange(n),truth,None]+1e-10).sum(1)
  correct=(h==truth)
  hits=sum(labels[i][:-1]==labels[m[i]][:-1] for i in L)
  blindnull=(R[truth[P]]==m[L]).sum(1)
  assert hits==blindnull[0]
  print("blind_null",round(blindnull.mean(),2),np.mean(blindnull>=hits))
  for i,l in enumerate(L):print(name,labels[l],labels[R[h[i]]],rank[i],labels[m[l]],sep='\t',file=out)
  null=(truth[P]==h).sum(1)
  local=[]
  for g in gs:
   shuffled=rng.permutation(g)
   local.extend(shuffled[assign(b[np.ix_(g,truth[shuffled])])])
  # randomise column order independently for constrained matching below
  print(name,'assigned',correct.sum(),'top1/5',sum(rank==1),sum(rank<=5),'median',np.median(rank),'unknown',hits,'null',round(null.mean(),2),np.mean(null>=null[0]),'within',sum(local==np.concatenate(gs)))
  if name=='mixed':
   print('hits',sorted(int(labels[i][1:-1]) for i in L if labels[i][:-1]==labels[m[i]][:-1]))
   # Estimate links between inferred leaves without using folio numbers.
   edges=[]
   for i in range(n):
    for j in range(i):
     edges.append((a[[L[i],R[h[i]]]][:,[L[j],R[h[j]]]].mean(),i,j))
   links=[[] for _ in L]; comp=np.arange(n)
   for _,i,j in sorted(edges,reverse=True):
    if comp[i]!=comp[j] and max(len(links[i]),len(links[j]))<2:
     links[i].append(j);links[j].append(i);comp[comp==comp[i]]=comp[j]
   path=[next(i for i,l in enumerate(links) if len(l)==1)]
   while len(path)<n:path.append(next(i for i in links[path[-1]] if i not in path))
   nums=np.array([int(p[1:-1]) for p in labels[L]])
   order=np.argsort(np.argsort(nums))
   score=(abs(np.diff(order[P][:,path],axis=1))==1).sum(1)
   print('adjacent',score[0],score.mean(),np.mean(score>=score[0]))
   (D/(book+'-order.txt')).write_text(' '.join(labels[L[i]]+'/'+labels[R[h[i]]] for i in path)+'\n')
 out.close()
 # Per-feature contribution to excess similarity over within-group alternatives
 def contributions(x,keys):
  left=x[L];right=x[R[truth]].copy()
  for g in groups.values():right[g]-=right[g].mean(0)
  z=np.vstack([np.einsum('ij,kij->kj',left,right[p]) for p in np.array_split(P,100)])
  std=z.std(0)
  t=(z-z.mean(0))/np.maximum(std,1e-12)
  peak=t.max(1)
  with open(D/(book+'-'+keys[0]+'.tsv'),'w') as f:
   print('feature','excess','z','p_max',sep='\t',file=f)
   for j in np.argsort(-z[0]):print(keys[1][j],z[0,j]/sum(map(len,gs)),t[0,j],np.mean(peak>=t[0,j]-1e-9),sep='\t',file=f)
 contributions(I,("inner",ic))
 contributions(X,('grams',cols))
 contributions(C,('letters',matrix(words,list)[1]))
if __name__=="__main__":
 for book in iv.FILES:run(book)
