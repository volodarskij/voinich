from catalog import *
def run(book):
 rows=list(windows(book,1));results=[];detail=[]
 models=['frequency','left','right','combined','frame']
 for g in sorted(set(r[3] for r in rows)):
  tr=[r for r in rows if r[3]!=g]
  count=Counter(x for l,r,x,*_ in tr)
  words=sorted(count);v={w:i for i,w in enumerate(words)}
  base=np.array([count[w] for w in words],float);base/=base.sum()
  a,b,c=defaultdict(Counter),defaultdict(Counter),defaultdict(Counter)
  for l,r,x,*_ in tr:
   a[l][v[x]]+=1;b[r][v[x]]+=1;c[l,r][v[x]]+=1
  def smooth(d,prior,k):
   t=prior*k
   for i,n in d.items():t[i]+=n
   return t/(k+d.total())
  left={};right={}
  for l,r,x,q,s,i in rows:
   if q!=g or x not in v:continue
   if l not in left:left[l]=smooth(a[l],base,30)
   if r not in right:right[r]=smooth(b[r],base,30)
   L=left[l];R=right[r];mix=L*R/base;mix/=mix.sum()
   frame=smooth(c[l,r],mix,30)
   d=dict(id=i,q=q,section=s,left=l,right=r,actual=x,examples=c[l,r].total())
   for name,t in zip(models,[base,L,R,mix,frame]):
    d[name]=words[t.argmax()];d[name+'_bits']=-np.log2(t[v[x]])
   detail.append(d)
 write(D/(book+'-predictions.tsv'),detail)
 for subset,sel in [('all',detail),('known',[d for d in detail if d['examples']]),('repeated',[d for d in detail if d['examples']>=2])]:
  q=np.array([r['q'] for r in sel]);u=np.unique(q)
  signs=1-2*((np.arange(2**len(u))[:,None]>>np.arange(len(u)))&1)
  for name in models:
   y=np.array([r[name+'_bits'] for r in sel]);hits=sum(r[name]==r['actual'] for r in sel)
   gain=np.array([r['combined_bits'] for r in sel])-y
   delta=np.array([gain[q==g].sum() for g in u])
   results.append(dict(subset=subset,model=name,n=len(sel),hits=hits,accuracy=hits/len(sel),bits=y.mean(),gain=gain.mean(),wins=sum(delta>0),p=np.mean(signs@delta>=delta.sum()-1e-10)))
 write(D/(book+'-scores.tsv'),results)
for b in FILES:run(b)
