from build import *
import csv
def rows(name):
 with open(src/(name+'.tsv')) as f:return list(csv.DictReader(f,delimiter='\t'))
def save(name,head,vals):
 with open(P/(name+'.tsv'),'w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(head.split());w.writerows(vals)
r=[t for t in rows('predictions') if (t['k'],t['subset'],t['target'],t['context'])==('48','paired','EVA','EVA')]
ids=np.array([int(t['id']) for t in r]);assert len(set(ids))==1525
E,code=np.unique([t['glyph'] for t in rows('fragments')],return_inverse=True)
abc,y=np.unique(E[code[ids]],return_inverse=True)
assert all(abc[y[i]]==t['actual'] for i,t in enumerate(r))
allpred={};runs=[];detailed=[];scores=[];support=[]
for rep in range(3):
 z=np.load(P/f'codes{rep}.npz')
 for p in np.unique(pages):
  test=pages[ids]==p;train=~test
  prior=np.bincount(y[train],minlength=len(abc))+.5;prior/=prior.sum()
  def estimate(v,back=None):
   a,b=v[ids-1],v[ids+1]
   def count(val):
    _,idx=np.unique(val,return_inverse=True)
    t=np.zeros((idx.max()+1,len(abc)))
    np.add.at(t,(idx[train],y[train]),1)
    return t[idx[test]]
   l=count(a);rr=count(b);both=count(a.astype(int)*10000+b)
   sides=l+rr
   q=(sides+12*(prior if back is None else back))/(sides.sum(1,keepdims=True)+12)
   return (both+8*q)/(both.sum(1,keepdims=True)+8),np.mean(both.sum(1)>0)
  def record(k,name,q):
   allpred.setdefault((k,name),np.zeros((3,len(ids),len(abc))))[rep,test]=q
  eva,_=estimate(code);base,_=estimate(z[p+'base'])
  record(0,'EVA',eva);record(16,'base',base)
  for k in ks:
   flat,nf=estimate(z[p+'flat'+str(k)])
   v=z[p+'tree'+str(k)]
   assert np.array_equal(v//(k//16),z[p+'base'])
   leaf,nt=estimate(v);tree,_=estimate(v,base)
   support.append([rep,p,k,test.sum(),nf,nt])
   for name,q in [('flat',flat),('leaf',leaf),('tree',tree)]:
    record(k,name,q);record(k,'mix_'+name,.8*eva+.2*q)
def metrics(q,t):
 pred=q.argmax(1);return [(pred==t).mean(),-np.log2(q[np.arange(len(t)),t]).mean()]
for (k,name),probs in allpred.items():
 assert np.allclose(probs.sum(2),1)
 mean=probs.mean(0)
 for p in ['all',*np.unique(pages)]:
  mask=np.ones(len(y),bool) if p=='all' else pages[ids]==p
  vals=np.array([metrics(a[mask],y[mask]) for a in probs])
  scores.append([k,name,p,mask.sum(),*vals.mean(0),vals[:,0].min(),vals[:,0].max(),*metrics(mean[mask],y[mask])])
  for rep,v in enumerate(vals):runs.append([k,name,p,rep,*v])
 for i,j in enumerate(ids):
  detailed.append([k,name,pages[j],j,abc[y[i]],abc[mean[i].argmax()],mean[i].max(),mean[i,y[i]],*[abc[a[i].argmax()] for a in probs]])
save('scores','k model page n meanAccuracy meanBits minAccuracy maxAccuracy ensembleAccuracy ensembleBits',scores)
save('runs','k model page seedIndex accuracy bits',runs)
save('cases','k model page id actual ensemble confidence actualProb run0 run1 run2',detailed)
save('support','seedIndex page k n flatPairSeen treePairSeen',support)
for k,name,p,n,*vals in scores:
 if p=='all':print(k,name,*np.round(vals,5))
