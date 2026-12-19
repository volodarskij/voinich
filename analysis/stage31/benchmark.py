"""Known herbal texts. Count caption hits with equal amounts of prose and measure false rivals."""
from data31 import *
from math import comb
import numpy as np
rng=np.random.default_rng(3113)
draws=10000
def study(lang):
 idx,L,A=zip(*list(corpus(lang)));sizes=np.array(list(map(len,A)))
 H=len(L)
 print(lang,'n',H,'median title/length',np.median(list(map(len,L))), np.median(sizes))
 exact=np.zeros((H,H),bool);rad=np.zeros_like(exact)
 with (B/f'tests/bench_{lang}.tsv').open('w') as f:
  print('id','label','size','first','first_stem','example','other_full','other_stem',sep='\t',file=f)
  loc=[]
  for i,w in enumerate(L):
   pos=[];st=[]
   for j,art in enumerate(A):
    for k,t in enumerate(art):
     m=t==w;u=m or stem(w,t)
     if m:exact[i,j]=True
     if u:rad[i,j]=True
     if i==j:
      if m:pos.append(k+1)
      if u:st.append(k+1)
   print(idx[i],w,len(A[i]),pos[0] if pos else '-',st[0] if st else '-',A[i][st[0]-1] if st else '-',exact[i].sum()-exact[i,i],rad[i].sum()-rad[i,i],sep='\t',file=f)
   loc.append((pos,st))
 for meth,X in [('exact',exact),('exact_or_stem',rad)]:
  print(meth,'all',np.trace(X),'unique',sum(np.diag(X)&(X.sum(1)==1)),'false',X.sum()-np.trace(X),'/',H*(H-1),'top1_random_tie',round(sum(1/r.sum() if r[i] else 0 for i,r in enumerate(X)),2))
  p=[l[int(meth!='exact')] for l in loc]
  print('hits within 1 5 10 20 50',*[sum(bool(q) and q[0]<=n for q in p) for n in (1,5,10,20,50)])
  for subset in [list(range(17)),strong]:
   caps=np.array([len(ms()[1][i]) for i in subset]);K=len(caps)
   sample=np.argpartition(rng.random((draws,H)),K-1,axis=1)[:,:K]
   sample=np.take_along_axis(sample,np.argsort(rng.random((draws,K)),axis=1),axis=1)
   u=sizes[sample];d=np.minimum(u,caps)
   off=rng.integers(0,u-d+1)
   def hits(offset):
    cnt=np.zeros_like(sample,dtype=bool)
    for it in range(max(map(len,p))):
     arrival=np.array([q[it] if it<len(q) else -1 for q in p])[sample]
     cnt |= (arrival>offset)&(arrival<=offset+d)
    return cnt.sum(1)
   pref=hits(0);rand=hits(off)
   print(' K',K,'full P0 %.7g'%(comb(H-int(np.trace(X)),K)/comb(H,K)),'prefix mean %.3f zero %d'%(pref.mean(),(pref==0).sum()),'random mean %.3f zero %d'%(rand.mean(),(rand==0).sum()),'in',draws)
if __name__=='__main__':
 for lang in ['la','de','nat','en']:study(lang)
 for book in FILES:
  L,A,_=ms(book)
  for match in [lambda w,t:w==t,lambda w,t:w==t or stem(w,t)]:
   x=[[t for t in a if match(w,t)] for w,a in zip(L,A)]
   print(book,'full',sum(bool(s) for s in x),'strong',sum(bool(x[i]) for i in strong),x)
