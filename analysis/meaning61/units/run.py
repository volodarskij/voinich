import numpy as np, csv, collections
def read():
 with open('slots.tsv') as f:return list(csv.DictReader(f,delimiter='\t'))
def save(name,h,r):
 with open(name+'.tsv','w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(h.split());w.writerows(r)
def code(x):return np.unique(x,return_inverse=True)[1]
def blocks(*a):
 vals=np.zeros_like(a[0])
 for n in a:vals=vals*(n.max()+1)+n
 return code(vals)
def train(indices,quire):
 # Pre-compute disjoint training counts for each query in the held-out quire.
 b=blocks(indices,quire)
 d=np.bincount(indices)[indices]-np.bincount(b)[b]
 return d,lambda x:np.bincount(indices,x)[indices]-np.bincount(b,x)[b]
def odds(q):return q/(1-q)
def bits(q,y):return -np.log2(np.where(y,q,1-q))
def process(source,R):
 rng=np.random.default_rng(198)
 rows=[r for r in R if r['source']==source]
 def v(k):return np.array([r[k] for r in rows])
 pages=np.array([s.split('.')[0] for s in v('word')])
 quire=code(v('quire'));p=code(v('prefix'));f=code(v('first'));s=code(v('suffix'));g=code(v('pos'))
 y=(v('middle')=='k').astype(int)
 mats=[train(m,quire) for m in (p*0,g,p,blocks(p,f),blocks(p,s),s)]
 def probs(z,small=False):
  d,m=mats[0];base=(m(z)+.5)/(d+1)
  def update(j,parent):
   d,m=mats[j]
   return (m(z)+8*parent)/(d+8)
  pre=update(2,base);ratio=odds(pre)*odds(update(5,base))/odds(base)
  shared=ratio/(1+ratio)
  if small:return pre,shared
  return [base,update(1,base),pre,update(3,pre),update(4,pre),shared]
 def advantage(z):
  pre,shared=probs(z,True)
  return (bits(pre,z)-bits(shared,z)).mean()
 P=probs(y);A=np.array([bits(q,y) for q in P]);hits=np.array([(q>=.5)==y for q in P])
 target=np.isin(pages,['f113r','f113v','f114r','f114v'])
 selections={'all':y>=0,'f113-114':target,'other':~target,'newFrame':mats[4][0]==0,'qox':v('prefix')=='qo'}
 for q in sorted(set(v('quire'))):selections['quire'+q]=v('quire')==q
 for subset,mask in selections.items():
  for method,l,h in zip('base line prefix first whole shared'.split(),A,hits):
   summary.append([source,subset,method,int(mask.sum()),l[mask].mean(),h[mask].mean()])
 save('pred_'+source,'word actual base line prefix first whole shared',zip(v('word'),v('middle'),*P))
 print(source,len(y))
 for t in summary:
  if t[0]==source and t[1] in ['all','f113-114','other','newFrame','qox']:print(t[1],t[2],t[3],*(round(x,5) for x in t[4:]))
 # permutation preserving page, line position and prefix. Split each stratum by first glyph in the tougher test.
 for condition in ['basic','first']:
  group=blocks(code(pages),p,g,f if condition=='first' else p*0)
  a=np.argsort(group,kind='stable')
  def reorder(z):return z[np.lexsort((rng.random(len(y)),group))][inv]
  inv=np.argsort(a)
  r=rng.random(max(s)+1)[s]
  assigned=np.lexsort((r,group))
  positive=np.empty_like(y);positive[assigned]=y[np.lexsort((y,group))]
  obs=advantage(y);alt=advantage(positive)
  null=np.array([advantage(reorder(y)) for i in range(1999)])
  def pv(x):return (1+int((null>=x-1e-12).sum()))/(len(null)+1)
  result=[source,condition,obs,null.mean(),np.quantile(null,.95),pv(obs),alt,pv(alt)]
  permutations.append(result);print('permutation',result)
 # 2x2 motif stratified on page. Draw number of k in edy with both margins fixed per page.
 mm=(v('prefix')=='qo')&np.isin(v('suffix'),['aiin','edy'])
 counts=collections.Counter(zip(pages[mm],v('suffix')[mm],v('middle')[mm]))
 sim=np.zeros(19999);obs=ex=0
 ys=[]
 for leaf in sorted(set(pages[mm])):
  ka,ta,ke,te=[counts[leaf,e,m] for e in ['aiin','edy'] for m in ['k','t']]
  ys.append([leaf,ka,ta,ke,te]);obs+=ke;ex+=(ka+ke)*(ke+te)/(ka+ta+ke+te)
  sim+=rng.hypergeometric(ka+ke,ta+te,ke+te,len(sim))
 save('motif_'+source,'page qokaiin qotaiin qokedy qotedy',ys)
 for subset,mask in [('all',mm),('f113-114',mm&target)]:
  print('motif',subset,collections.Counter(v('prefix')[mask]+v('middle')[mask]+v('suffix')[mask]))
 print('motif permutation',obs,ex,(1+(np.abs(sim-ex)>=abs(obs-ex)-1e-10).sum())/(1+len(sim)))
summary=[];permutations=[]
for source in ['T1','ZL']:process(source,read())
save('models','source subset model n bits accuracy',summary)
save('permutations','source control observed nullmean null95 p positive positiveP',permutations)
