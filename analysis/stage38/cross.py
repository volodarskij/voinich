from robust import *
from itertools import permutations
def run():
 by=defaultdict(list);y=labels('heads',0);lang=np.array([raw[p][0].lang for p in ids]);q=np.array(qs)
 for i,p in enumerate(ids):
  if y[i]>=0:by[sheets[i]].append(i)
 by={k:v for k,v in sorted(by.items())if len(set(y[v]))>1}
 sB={k:v for k,v in by.items()if lang[v[0]]=='B'}
 variants=list(product(*(sorted(set(permutations(y[v])))for v in sB.values())))
 joint=np.array([list(x)for x in product((1,-1),repeat=len(set(q)))])
 signs=joint[:,[sorted(set(q)).index(a)for a in q]]
 out=[];views=[];detail=[]
 for tag,ed,join in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
  names,_,original=similarity(sets(ed,join))
  for drop in ['','four','E','F','G',*sB]:
   A=original.copy()
   if drop=='four':A[:,[names.index(a)for a in ('dain','dal','s','dam')]]=0
   A/=np.linalg.norm(A,axis=1,keepdims=True)
   h=(lang[:,None]!=lang[None,:])&(q[:,None]!=q[None,:])
   M=h*(A@A.T)
   all_=np.tile(y,(1+len(variants)+len(signs),1))
   for j,v in enumerate(sB.values()):all_[1:1+len(variants),v]=[comb[j]for comb in variants]
   all_[-len(signs):]*=signs
   train=np.zeros_like(all_,dtype=float)
   used={k:v for k,v in by.items()if drop not in (k,k[0])}
   for k,v in used.items():train[:,v]=(all_[:,v]-all_[:,v].mean(axis=1,keepdims=True))/len(v)
   p=train@M;u=defaultdict(list)
   for k,v in used.items():
    i,j=map(np.array,zip(*combinations(v,2)))
    if not np.any((train[0]!=0)&h[:,v[0]]):continue
    D=p[:,i]-p[:,j];targets=np.sign(all_[:,i]-all_[:,j])
    rate=.5+.5*(targets*np.sign(np.where(abs(D)<1.e-10,0,D))).sum(axis=1)/np.count_nonzero(targets[0])
    for key in ('all',lang[v[0]]):u[key].append(rate)
   for key,vals in u.items():
    z=np.mean(vals,axis=0)
    out.append(dict(book=tag,drop=drop or 'none',group=key,n=len(vals),score=round(z[0],6),b_tail=int(sum(z[1:1+len(variants)]>=z[0]-1.e-10)),b_size=len(variants),q_tail=int(sum(z[-len(signs):]>=z[0]-1.e-10)),q_size=len(signs)))
   if drop:continue
   agg=Counter();sums=Counter()
   for k,v in sB.items():
    b=train[0,v]@A[v];a=(train[0]*h[v[0]])@A
    for i,w in enumerate(names):
     if abs(b[i]*a[i])<1.e-12:continue
     value=float(a[i]*b[i]);agg[w]+=value;sums[k]+=value
     detail.append(dict(book=tag,sheet=k,w=w,from_a=a[i],from_b=b[i],contribution=value))
   assert abs(sum(agg.values())-.5*train[0]@M@train[0])<1.e-10
   for w,x in agg.most_common():views.append(dict(book=tag,word=w,contribution=x,total=sum(agg.values()),**sums))
 write(T/'cross.tsv',out);write(T/'shared.tsv',views);write(T/'source_words.tsv',detail)
if __name__=='__main__':run()
