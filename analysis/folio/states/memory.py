from state import *
def run(book):
 rows=load(D/(book+'-events.tsv'));data=np.load(D/(book+'.npz'))
 fold=data['folds'];n=len(rows)
 y,j,w=np.array([[int(r['target']),names.index(r['family']),int(r['wid'])] for r in rows]).T
 q=np.array([r['q'] for r in rows])
 out=[]
 for t,name in enumerate(names):
  ix=np.where(j==t)[0];ys=y[ix];Q=q[ix]
  scores=defaultdict(lambda:np.zeros(len(ix)))
  for k,logits in enumerate(data['scores']):
   b=logits[ix];train=fold[ix]!=k
   positions=w[ix];e=ys-1/(1+np.exp(-b));features=[]
   for i,num in enumerate(ix):
    r=rows[num]
    if i==0 or rows[ix[i-1]]['page']!=r['page']:a=i
    left=max(a,np.searchsorted(positions,w[num]-16))
    def avg(lo,hi):
     keep=[v for v in range(lo,hi) if rows[ix[v]]['mask']!=r['mask']]
     return sum(e[v] for v in keep)/np.sqrt(2+len(keep))
    features.append([avg(a,left),avg(left,i)])
   x=np.array(features)
   scores['base'][~train]=b[~train]
   for model,cols in [('old',[0]),('recent',[1]),('both',[0,1])]:
    beta=logitfit(x[train][:,cols],ys[train],b[train])
    scores[model][~train]=b[~train]+x[~train][:,cols]@beta
  loss={m:np.logaddexp(0,s*(1-2*ys))/np.log(2) for m,s in scores.items()}
  for model,ref in [('both','base'),('both','old'),('both','recent')]:
   d=loss[ref]-loss[model]
   v=np.array([sum(d[Q==g]) for g in np.unique(Q)])
   signs=1-2*((np.arange(2**len(v))[:,None]>>np.arange(len(v)))&1)
   out.append(dict(family=name,ref=ref,gain=d.mean(),wins=int(sum(v>0)),p7=min(1,7*np.mean(signs@v>=v.sum()-1e-10)),acc=np.mean((scores[model]>=0)==ys)))
 write(D/(book+'-memory.tsv'),out)
for book in FILES:run(book)
