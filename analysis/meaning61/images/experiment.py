import numpy as np,csv,json
D=json.load(open('features.json'))
n=len(D);I=np.arange(n)
def col(k):return np.array([d[k] for d in D])
ids=col('p');fold=col('fold');sheets=col('sheet')
def sets(a):
 vocab=sorted(set.union(*map(set,a)))
 return np.array([[v in s for v in vocab] for s in map(set,a)],float)
word=sets([d['zl'] for d in D]);it=sets([d['it'] for d in D])
tri=sets([[w[j:j+3] for w in d['zl'] for j in range(len(w)-2)] for d in D])
def gram(a):
 a=a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-10)
 return a@a.T
def scale(a,tr):
 s=np.nanstd(a[tr],axis=0);m=np.nanmean(a[tr],axis=0)
 return np.nan_to_num((a-m)/np.where(s>1e-6,s,np.inf))
Y=np.c_[col('lab').astype(float),col('clr')]
cat=sets([d['other'] for d in D])
rng=np.random.default_rng(610)
choices=np.array([rng.permutation(np.r_[i,rng.choice(I[(fold==fold[i])&(I!=i)],19,replace=False)]) for i in I])
assert all(len(set(c))==20 and i in c and np.all(fold[c]==fold[i]) for i,c in enumerate(choices))
kin=np.array([sheets[c]==sheets[i] for i,c in enumerate(choices)])
sib=[I[sheets==sheets[i]] for i in I]
# all other sides of the same bifolio, repeated own index as zero-weight padding
small=np.array([np.pad(a,(0,4-len(a)),constant_values=i) for i,a in enumerate(sib)])
targets=np.c_[choices,small]
mask=(small!=I[:,None])
P=5000
perm=np.tile(I,(P,1))
for s in np.unique(sheets):
 a=I[sheets==s];perm[1:,a]=a[rng.random((P-1,len(a))).argsort(1)]
assert np.all(sheets[perm]==sheets)
ink=np.load('strokes.npz')['x']
# linear ridge map with intercept, fitted only on other gatherings
def smoother(K,tr,te):
 A=K[tr][:,tr];b=K[te][:,tr]
 mu=A.mean(0);A=A-mu-mu[:,None]+mu.mean()
 b=b-mu-b.mean(1,keepdims=True)+mu.mean()
 v=np.linalg.solve(A+np.eye(len(A)),b.T).T
 return v-v.mean(1,keepdims=True)+1/len(tr)
def kernels(tr):
 layout=scale(col('layout'),tr);inkx=scale(ink,tr)
 def lin(a):return a@a.T/a.shape[1]
 lay=lin(layout);stroke=lin(inkx);ctl=(lay+stroke)/2;W=gram(word)
 return dict(ZL=W,layout=lay,ink=stroke,control=ctl,plus=(ctl+W)/2,IT=gram(it),trigrams=gram(tri),labels=W,categories=W,positive=gram(sets([[str(j)+'_'+str(v) for j,v in enumerate(d['lab']) if v!=None] for d in D])))
def metrics(scores):
 a=scores[:,:,:20];s=np.take_along_axis(a,np.broadcast_to((choices==I[:,None]).argmax(1)[None,:,None],a.shape[:2]+(1,)),axis=2)
 hi=(a>s).sum(2);ties=(a==s).sum(2)
 wins=np.clip((1-hi)/ties,0,1);top3=np.clip((3-hi)/ties,0,1)
 rank=hi+(ties+1)/2
 q=scores[:,:,20:];pair=(((q<s)+.5*(q==s))*mask).sum(2)/mask.sum(1)
 return np.stack((rank,wins,top3,pair),2)
ks=[kernels(I[fold!=f]) for f in range(3)]
stats={};detail={};scores_out={}
for name in ks[0]:
 A=np.zeros((n,n));raw={'labels':Y[:,:5],'categories':cat}.get(name,Y)
 pred=1 if name=='positive' else P
 scores=np.empty((pred,n,24))
 for f in range(3):
  tr=I[fold!=f];te=I[fold==f]
  A[np.ix_(te,tr)]=smoother(ks[f][name],tr,te)
  y=scale(raw,tr)
  for start in range(0,pred,100):
   sl=slice(start,min(start+100,pred));v=y[perm[sl]]
   est=A[te]@v
   score=est@v.transpose(0,2,1)
   scores[sl,te,:]=np.take_along_axis(score,targets[te][None,:,:],axis=2)
 scores=scores.round(10);val=metrics(scores)
 detail[name]=val[0];stats[name]=val.mean(1);scores_out[name]=scores[0,:,:20]
 assert np.all(A[fold[:,None]==fold]==0)
 print(name,stats[name][0],flush=True)
def write(file,rows):
 with open(file,'w') as f:csv.writer(f,delimiter='\t').writerows(rows)
rows=[['model','metric','observed','null_mean','p','AB','CD','EFG']]
stats['gain'] = stats['plus']-stats['control'];detail['gain']=detail['plus']-detail['control']
for name,t in stats.items():
 for j,metric in enumerate(['rank','top1','top3','bifolio']):
  v=t[:,j];p=(v<=v[0]+1e-10).mean() if j==0 else (v>=v[0]-1e-10).mean()
  rows.append([name,metric,v[0],v[1:].mean() if len(v)>1 else '',p if len(v)>1 else '',*[detail[name][fold==f,j].mean() for f in range(3)]])
write('results.tsv',rows)
write('trials.tsv',[['folio','fold','bifolio','candidates','best_ZL',*detail]]+[[ids[i],fold[i],sheets[i],' '.join(ids[choices[i]]),ids[choices[i,scores_out['ZL'][i].argmax()]],*[t[i,0] for t in detail.values()]] for i in I])
json.dump([dict(id=d['p'],choice=ids[choices[i]].tolist(),scores={k:v[i].tolist() for k,v in scores_out.items()}) for i,d in enumerate(D)],open('choices.json','w'))
