"""Exploratory, after primary test. Transfer of frequencies of complete bodies."""
from scribe import prepare,TRAIN,TEST,Counter,defaultdict,math,re,np
def words(qs,k,join):
 for r,i,w,x in prepare(k,join,qs):
  t=re.match(r'(qo|[oy]?)([kt])(.*)',w)
  if t and r.lang in ('A','B'):
   p,h,b=t.groups()
   yield r.lang,h,p,b,x,r.q
class Lex:
 def __init__(self,k,join):
  c=defaultdict(Counter)
  for l,h,p,b,x,_ in words(TRAIN,k,join):
   if x:continue
   c[l,h,p][b]+=1
   c[l,h,'*'][b]+=1
  self.c=c
 def prob(self,l,h,p,b):
  total=self.c[l,h,'*']
  counts=self.c[l,h,p]
  base=total[b]/sum(total.values())
  if not base:return 0
  return (counts[b]+75*base)/(sum(counts.values())+75)
 def score(self,l,h,p,b):
  # Conditional mixture approximating k→yk / qok→ok for each h=k,t.
  ready=self.prob(l,h,p,b)
  donor=self.prob(l,h,'' if p=='y' else 'qo',b)
  if not ready:return 0.
  share=.60 if p=='y' else .35
  return math.log2((1-share)+share*donor/ready)
def test(k='ZL',join=True):
 print('\n==',k,'join',join)
 model=Lex(k,join)
 M=30000
 sets=defaultdict(list)
 for l,h,p,b,x,q in words(TEST,k,join):
  sets[l,h,p,x].append((b,q))
 for group in ['y','o','yo']:
  rng=np.random.default_rng(20261212)
  perm=np.zeros(M);null=np.zeros(M);alt=np.zeros(M);inject=np.zeros(M)
  obs=0.;n=0
  qperm=np.zeros(M)
  for l in 'AB':
   for h in 'kt':
    for p in group:
     def scores(pref,x,require_q=''):
      return np.array([model.score(l,h,p,b) for b,q in sets[l,h,pref,x] if not require_q or q==require_q])
     ready=scores(p,False);after=scores(p,True);donor=scores('' if p=='y' else 'qo',False)
     if not len(after):continue
     obs+=after.sum();n+=len(after)
     # Conditional permutation of gap labels within a fixed class.
     def shuffled(a,b):
      if not len(b):return np.zeros(M)
      both=np.r_[a,b]
      v=np.zeros(M)
      for j in range(0,M,500):
       keys=rng.random((500,len(both)))
       ix=np.argpartition(keys,len(b)-1,axis=1)[:,:len(b)]
       v[j:j+500]=both[ix].sum(axis=1)
      return v
     perm+=shuffled(ready,after)
     for q in TEST:qperm+=shuffled(scores(p,False,q),scores(p,True,q))
     base=rng.choice(ready,(M,len(after)))
     changed=rng.choice(donor,(M,len(after)))
     mixed=np.where(rng.random((M,len(after)))<(.60 if p=='y' else .35),changed,base)
     null+=base.sum(axis=1);alt+=mixed.sum(axis=1);inject+=changed.sum(axis=1)
  print('recipient',group,'n',n,'bits',round(obs,3))
  for name,z in [('perm',perm),('perm by quire',qperm),('ready',null),('mixture',alt),('all replaced',inject)]:
   print(f'  {name:16s} mean {z.mean():6.2f}, sd {z.std():5.2f}, p+ {(1+(z>=obs-1e-8).sum())/(M+1):.4f}, p- {(1+(z<=obs+1e-8).sum())/(M+1):.4f}, reject fraction (bootstrap cutoff) {(z>np.quantile(null,.975)).mean():.3f}')
if __name__=='__main__':
 test()
 test('IT')
