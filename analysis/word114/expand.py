from parts import *
from whole import make
def additions(train):
 freq,support,alts=learn(train)
 missing=Counter();ex={}
 for w,n in freq.items():
  for s in [0,1]:
   for x,a in forms(w,s):
    for b,h in alts[s,a]:
     v=merge(x,b,s)
     if v not in freq:
      score=h*np.log1p(n)
      if score>missing[v]:missing[v]=score;ex[v]=(w,s,a,b)
 return missing,ex
def run(stage):
 train,test=data(stage,True)
 miss,ex=additions(train);vocab,ix,lengths,score=make(train)
 top=[w for w,n in miss.most_common(4000)]
 if stage==2:save('generated','form source side was now',([show(w),show(ex[w][0]),ex[w][1],show(ex[w][2]),show(ex[w][3])] for w in top))
 old=np.array([w in ix for w,*_ in test]);new=np.array([w in settop for settop in [set(top)] for w,*_ in test])
 # Conditional likelihood ratios based on the same training corpus
 counts=Counter(t[0] for t in train);b=np.array([counts[w] for w in vocab],float);b/=b.sum()
 extra=np.array([miss[w] for w in top]);extra/=extra.sum()
 weights=[]
 for k in [0,1]:
  e=np.zeros((D,D))
  for w,l,r,*_ in train:
   nb=(l,r)[k]
   if nb:e[nb[k-1],w[-k]]+=1
  m=e.sum(0)+.5;m/=m.sum()
  weights.append((e+32*m)/(e.sum(1,keepdims=True)+32)/m)
 words=vocab+top;first=np.array([w[0] for w in words]);last=np.array([w[-1] for w in words]);ln=np.array(list(map(len,words)))
 lookup={w:j for j,w in enumerate(words)}
 out=[];detail=[]
 for h in [0,1]:
  for mass in [0,.05,.15,.3]:
   prior=np.r_[(1-mass)*b,mass*extra];hits=[];rank=[]
   for w,l,r,i,j in test:
    q=prior*weights[0][l[-1],first]*weights[1][r[0],last]
    if h:q[ln!=len(w)]=0
    ixw=lookup.get(w,-1)
    rr=1+sum1(q,ixw) if ixw>=0 and q[ixw]>0 else len(q)+1
    rank.append(rr)
    if stage==2 and mass==.15:detail.append([h,names[i],j+1,show(w),int(w in ix),show(words[q.argmax()]) if q.max()>0 else '-',rr if rr<=len(q) else '-'])
   z=np.array(rank)
   out.append([stage,h,mass,len(test),sum(~old),sum(new) if mass else 0,sum(z==1),sum(z<=5),sum((z<=5)&~old),sum((z<=50)&~old)])
 if stage==2:save('openCases','lengthKnown line ordinal actual known guess rank',detail)
 return out
def sum1(q,i):return np.count_nonzero(q>q[i])+np.count_nonzero(q[:i]==q[i])
if __name__=='__main__':save('open','stage lengthKnown mass n new covered hits top5 newTop5 newTop50',run(1)+run(2))
