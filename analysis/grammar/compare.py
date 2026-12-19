from fit import *
def compact(c,threshold):
 m=Auto(c,2)
 for h in list(m.a):
  if len(h)==2 and sum(m.d[h].values())<threshold:del m.a[h]
 return m
def select():
 c,r=corpus(1);t=np.array([x[2] for x in r]);res=[]
 for h in (1,2,4,8,16,32,64,128,256,512,1024,2048):
  m=compact(c,h);res.append([h,len(m.a),sum(len(m.d[k]) for k in m.a),*metric(predict(m,r),t)])
 best=min(x[-1] for x in res)
 chosen=max(x[0] for x in res if x[-1]<=best+.02)
 save('pruning','threshold states entries accuracy bits selected',([*x,int(x[0]==chosen)] for x in res))
 return chosen
threshold=select();c,r=corpus(2);t=np.array([x[2] for x in r])
m=compact(c,threshold)
save('compact','state next count probability',((fmt(h),signs[j],n,m.a[h][j]) for h in m.a for j,n in m.d[h].items()))
print('threshold, contexts, transitions',threshold,len(m.a),sum(len(m.d[h]) for h in m.a))
R={k:np.load(P.parent/'states/predictions.npz')[k] for k in ['HMM64','text','hybrid']}
R['compact']=predict(m,r)
for k in ('auto','blocks','slots','six/blocks','six/slots'):
 if (P/(k+'.npy')).exists():R[k]=np.load(P/(k+'.npy'))
for k in list(R)[3:]:
 for base in ['text','hybrid']:R[base+'+'+k]=.9*R[base]+.1*R[k]
groups=np.array(['uncertain' if 1 in w else 'seen' if w in c else 'new' for w,*_ in r])
L=np.array([x[3] for x in r]);pg=np.array([s.split('.')[0] for s in L]);lines=np.unique(L)
rng=np.random.default_rng(719);g=[np.flatnonzero(np.char.startswith(lines,p+'.')) for p in np.unique(pg)]
draw=np.hstack([rng.choice(d,(5000,len(d))) for d in g])
score=[];changes=[]
for key,q in R.items():
 assert np.allclose(q.sum(1),1)
 for tag in ['all','new','seen','uncertain',*np.unique(pg)]:
  mask=np.ones(len(t),bool) if tag=='all' else (groups==tag)|(pg==tag)
  v=metric(q[mask],t[mask]);score.append([key,tag,sum(mask),round(v[0]*sum(mask)),*v])
 if '+' in key:
  old=R[key.split('+')[0]]
  gain=(q.argmax(1)==t).astype(int)-(old.argmax(1)==t)
  b=np.log2(q[np.arange(len(t)),t]/old[np.arange(len(t)),t])
  sums=np.array([[sum(L==l),gain[L==l].sum(),b[L==l].sum()] for l in lines])
  n,h,s=sums[draw].sum(1).T
  changes.append([key,sum(gain>0),sum(gain<0),gain.mean(),*np.percentile(h/n,[2.5,97.5]),b.mean(),*np.percentile(s/n,[2.5,97.5])])
save('scores','model group n hits accuracy bits',score)
save('changes','model gains losses delta lo hi bitSaving loBits hiBits',changes)
save('cases','line pos group word mask actual '+' '.join(R),([line,j,groups[i],fmt(w),fmt(w[:z])+' _ '+fmt(w[z+1:]),abc[v],*[abc[q[i].argmax()] for q in R.values()]] for i,(w,z,v,line,j) in enumerate(r)))
np.savez_compressed(P/'outputs.npz',**R)
