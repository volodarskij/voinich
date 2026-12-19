from choose import *
def coherent(z,labels):
 order=sorted(set(labels))
 return order,np.asarray([np.sum(z[:,np.array(labels)==c],axis=1) for c in order]).T
def refperm(z,labels):
 q,c=coherent(z,labels)
 basis=np.array(list(itertools.product([-1,1],repeat=len(q))),dtype='i2')
 return ((c@basis.T)>=c.sum(1,keepdims=True)).mean(1)
def trials(pairs,nsim=4000):
 rng=np.random.default_rng(31240)
 # Full matched-scope-independent probabilities, from item counts across all P0
 tally=defaultdict(Counter)
 for r in read('ZL',True):
  if r.kind=='P0':
   for w,b in zip(r.words[1:],r.cuts):
    if w and b in ('<->','.'):tally[b][int(w[0] in 'yds')-int(w[0] in 'qktpf')]+=1
 print(tally)
 choices=[-1,0,1]
 def draw(key):
  return rng.choice(choices,size=(nsim,len(pairs)),p=[tally[key][v]/tally[key].total() for v in choices])
 for key in ('.','<->'):
  z=draw(key)-draw('.');p=refperm(z,[indexes[k]['q'] for k,m in pairs])
  print(key,'mean',z.sum(1).mean(),'range',np.percentile(z.sum(1),[2.5,97.5]),'p<=.025',np.mean(p<=.025))
if __name__=='__main__':
 for s in ('same','broad'):
  pairs=[(t['gap'],t['dot']) for t in load(D/'matches.tsv') if t['series']==s]
  print(s,len(pairs));trials(pairs)
