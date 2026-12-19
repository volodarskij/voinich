from experiment import *
for b in FILES:
 out=[]
 for pre in ['qok','ok','qot','ot']:
  a,_=build(b,pre)
  groups=defaultdict(list)
  for r in a:
   if r['right']:groups[r['page']].append(r)
  for key in ['q','c','o','s','l','d']:
   rng=np.random.default_rng(42);null=np.zeros(9999)
   obs=n=0
   for rows in groups.values():
    k=sum(t['right'][0]==key for t in rows);h=sum(1-t['A'] for t in rows)
    obs+=sum(1-t['A'] for t in rows if t['right'][0]==key)
    n+=k
    null+=rng.hypergeometric(h,len(rows)-h,k,len(null))
   p=(1+sum(abs(null-null.mean())>=abs(obs-null.mean())-1e-10))/10000
   out.append(dict(prefix=pre,right=key,n=n,dy=obs,expected=null.mean(),p24=min(1,p*24)))
 write(D/(b+'-edges.tsv'),out)
