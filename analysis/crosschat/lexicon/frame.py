from mask_network import *
def groups(ed,mode,region):
 g=defaultdict(list)
 for r in read(ed,mode=='join'):
  if r.kind!='P0' or (r.q in ['M','T'])!=region:continue
  rows=[]
  for i,w in enumerate(r.words[1:-1],1):
   a,b=r.words[i-1],r.words[i+1]
   if not w or not a or not b or w in (a,b) or r.cuts[i-1:i+1]!=['.','.']:continue
   rows.append((a,w,b,r.name,i))
  if mode=='one' and rows:rows=[rows[(r.line*7919)%len(rows)]]
  if mode=='spaced':rows=[t for t in rows if t[4]%3==r.line%3]
  for t in rows:g[r.p,t[1]].append(t)
 return {k:v for k,v in g.items() if len(v)>1}
def calc(g):
 rng=np.random.default_rng(42);n=5000
 stats=np.zeros((n,3),int);by=defaultdict(lambda:np.zeros(6))
 buckets=defaultdict(list)
 for key,v in g.items():
  buckets[len(v)].append((key,v))
 for m,block in buckets.items():
  for start in range(0,len(block),32):
   chunk=block[start:start+32];z=len(chunk);idx={};ab=np.array([[[[idx.setdefault((j,x),len(idx)) for j,x in enumerate((*cls(t[i]),t[i]))] for i in [0,2]] for t in v] for k,v in chunk])
   a,b=ab[:,:,0],ab[:,:,1]
   perm=rng.random((n,z,m)).argsort(2);perm[0]=np.arange(m)
   stats+=(a==b[np.arange(z)[None,:,None],perm]).sum((1,2))
   obs=(a==b).sum(1);ex=(a[:,:,None,:]==b[:,None,:,:]).sum((1,2))/m
   for ((p,w),v),o,e in zip(chunk,obs,ex):by[w]+=np.r_[o,e]
 return stats,by
if __name__=='__main__':
 for ed in ['ZL','IT']:
  for region in [True,False]:
   for mode in ['full','spaced','one']+(['join'] if ed=='ZL' else []):
    g=groups(ed,mode,region);stats,by=calc(g)
    print(ed,region,mode,len(g),sum(map(len,g.values())),stats[0],stats.mean(0).round(1),(stats>=stats[0]).mean(0))
    if mode=='full':
     write(D/f'{ed}_{region}_frame.tsv',[dict(w=w,prefix=a,end=b,same=c,ep=x,ee=y,es=z) for w,(a,b,c,x,y,z) in sorted(by.items(),key=lambda t:t[1][4]-t[1][1])])
