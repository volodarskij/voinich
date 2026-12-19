from tokens import *
train,_=data(2)
a=Counter(w for w,*_ in train);b=Counter(w for i in np.where(split==2)[0] for w in S[i] if w)
idx={s:i for i,s in enumerate(signs)}
rows=[]
for tag,side,u,v in [('o/qo',0,('o',),('q','o')),('l/r',1,('l',),('r',)),('dy/y',1,('d','y'),('y',)),('zero/d',0,(),('d',))]:
 x,z=[tuple(idx[s] for s in t) for t in [u,v]]
 for w in a:
  if len(w)<len(x)+2:continue
  if side==0 and w[:len(x)]==x:base=w[len(x):];other=z+base
  elif side==1 and w[-len(x):]==x:base=w[:-len(x)];other=base+z
  else:continue
  if a[other] and b[w] and b[other]:rows.append([tag,show(base),show(w),show(other),a[w],a[other],b[w],b[other]])
save('stable','pair shared formA formB trainA trainB testA testB',sorted(rows,key=lambda a:-min(a[-2:])))
