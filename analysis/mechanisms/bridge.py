from sim import *
from transfer import freq,sm
bins=defaultdict(list)
for w in src:bins[len(w)].append(w)
@lru_cache(None)
def weights_for(length,left):
 n=min(length,7);g=freq[()];prior=(g+.5)/(g.sum()+D*.5)
 a=sm(prior,freq['n',n]);b=sm(prior,freq['end',left])
 prob=sm((a+b)/2,freq['nend',n,left])
 return np.cumsum([prob[w[0]]/a[w[0]] for w in bins[length]])
def bridged(seed):
 r=random.Random(seed);out=[]
 for p in target:
  for row in p:
   left=None
   for w in row:
    if not w:left=None;continue
    v=r.choice(bins[len(w)]) if left is None else r.choices(bins[len(w)],cum_weights=weights_for(len(w),left),k=1)[0]
    out.append(v);left=v[-1]
 return out
def link(book):
 x=np.array([(a[-1],b[0]) for p in book for row in p for a,b in zip(row,row[1:]) if a and b])
 b=np.bincount(x[:,0]*D+x[:,1],minlength=D*D).reshape(D,D)
 return entropy(b.sum(0))+entropy(b.sum(1))-entropy(b)
def job(t):
 mode,i=t
 if mode=='bridge':s=bridged(i+3000)
 elif mode=='iidLen':
  r=random.Random(16900+i);s=[r.choice(bins[len(w)]) for p in target for row in p for w in row if w]
 else:s=generate(mode,i%3 if i<60 else 3,9317+i,i>=60)
 book=inject(s)
 return [mode,i,link(book),*(evaluate(book) if mode=='bridge' else [])]
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(5) as pool:r=pool.map(job,[(m,i) for m in models+['iidLen','bridge'] for i in range(90)])
 save('bridgeRuns','model run linkBits '+' '.join(fields),[v for v in r if v[0]=='bridge'])
 save('linksByModel','model mean low high',([m,np.mean(x),*np.quantile(x,[.025,.975])] for m in models+['iidLen','bridge'] for x in [[v[2] for v in r if v[0]==m]]))
 print(np.mean([v[2:] for v in r if v[0]=='bridge'],0))
