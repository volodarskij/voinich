from tokens import *
rng=np.random.default_rng(114)
a=list(csv.DictReader(open(P/'stems.tsv'),delimiter='\t'))
w=[x['word'].split('.') for x in a]
d=np.array([len(x)-len(t['reduced'].split('.')) for x,t in zip(w,a)])
groups=[np.array([j for j,x in enumerate(w) if len(x)==l]) for l in set(map(len,w))]
trim=np.array([int('.'.join(x[k:])==t['reduced']) for x,k,t in zip(w,d,a)])
def count():
 z=np.arange(len(w))
 for g in groups:z[g]=rng.permutation(g)
 return len({tuple(x[d[j]:] if trim[j] else x[:len(x)-d[j]]) for x,j in zip(w,z)})
c=np.array([count() for _ in range(1999)])
print('random',np.percentile(c,[2.5,50,97.5]),c.mean())
save('randomCuts','run types',enumerate(c))
p=list(csv.DictReader(open(P/'predictions.tsv'),delimiter='\t'))
out=[]
for h in '01':
 sub=[t for t in p if t['corpus']=='T' and t['lengthKnown']==h]
 u=[t for t in sub if t['model']=='frequency'];v=[t for t in sub if t['model']=='edges']
 assert len(u)==len(v)==1060
 for k in [1,5]:
  def hit(r):return int(r['actual'] in [r[x] for x in ['first','second','third','fourth','fifth'][:k]])
  diff=np.array([hit(b)-hit(a) for a,b in zip(u,v)])
  L=np.array([r['line'] for r in u]);lines=np.unique(L)
  g=[np.flatnonzero(np.char.startswith(lines,f+'.')) for f in focus]
  sample=np.hstack([rng.choice(z,(5000,len(z))) for z in g])
  data=np.array([[sum(L==l),sum(diff[L==l])] for l in lines])
  n,delta=data[sample].sum(1).T
  out.append([h,k,sum(diff>0),sum(diff<0),diff.mean(),*np.percentile(delta/n,[2.5,97.5])])
save('wordChanges','lengthKnown top gains losses delta lo hi',out)
