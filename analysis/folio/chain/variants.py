from chain import *
from source import read
def run(book):
 rng=np.random.default_rng(42)
 out=[];preds=[];tests=[];null=[]
 pairs=[('o','qo'),('ch','sh'),('k','t'),('ckh','cth'),('a','o'),('d','s')]
 for x,y in pairs:
  data=[]
  for r in read(book):
   if r.kind!='P0':continue
   for j,(prev,w) in enumerate(zip(r.words,r.words[1:])):
    if not prev or not w or r.cuts[j]!='.':continue
    h,b=split(w,'unit')
    if h in [x,y] and b:data.append((r.q,r.p,b,prev[-1],int(h==y),r.name+'.w'+str(j+2)))
  family=x+'/'+y
  for fold in sorted({v[0] for v in data}):
   count=defaultdict(Counter)
   for q,p,b,l,z,loc in data:
    if q!=fold:count[b][z]+=1
   def base(b):return (count[b][1]+.5)/(count[b].total()+1)
   adjust=defaultdict(lambda:np.zeros(2))
   for q,p,b,l,z,loc in data:
    if q!=fold and min(count[b].values())>=1 and len(count[b])==2:
     a=base(b);adjust[l]+=[z-a,a*(1-a)]
   for q,p,b,l,z,loc in data:
    if q!=fold or not count[b][1] or not count[b][0]:continue
    a=base(b);u,v=adjust[l]
    new=1/(1+(1-a)/a*math.exp(-u/(v+3)))
    preds.append(dict(family=family,loc=loc,tail=b,last=l,actual=z,base=a,context=new))
  sel=[r for r in preds if r['family']==family]
  if sel:
   z=np.array([r['actual'] for r in sel])
   vals=[]
   for model in ['base','context']:
    p=np.array([r[model] for r in sel])
    vals.extend([np.mean((p>=.5)==z),-np.log2(np.where(z,p,1-p)).mean()])
   out.append(dict(family=family,n=len(sel),base=vals[0],context=vals[2],gain_bits=vals[1]-vals[3]))
  groups=defaultdict(list)
  for q,p,b,l,z,loc in data:groups[p,b].append((l,z))
  for end in 'ynrl':
   total=np.zeros(10000);N=K=H=B=0
   for g in groups.values():
    n=len(g);k=sum(l==end for l,z in g);h=sum(z for l,z in g)
    if k==0 or k==n or h==0 or h==n:continue
    a=sum(z for l,z in g if l==end);B+=1
    total[0]+=a;total[1:]+=rng.hypergeometric(h,n-h,k,9999)
    N+=n;K+=k;H+=h
   if B:
    tests.append(dict(family=family,end=end,groups=B,n=N,after=total[0]/K,other=(H-total[0])/(N-K),observed=total[0],expected=total.mean()))
    null.append(abs(total-total.mean())/max(total.std(),1e-10))
 for r,t in zip(tests,null):r['p_bonf']=min(1,len(null)*np.mean(t>=t[0]-1e-9))
 write(D/(book+'-effects.tsv'),tests);write(D/(book+'-variants.tsv'),out);write(D/(book+'-predictions.tsv'),preds)
for b in FILES:run(b)
