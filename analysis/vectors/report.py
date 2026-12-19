from train import *
results=[];cases=[];changes=[]
for scope in ['T','all']:
 r=dict(np.load(P/(scope+'.npz')))
 r['interior']=np.load(P/(scope+'_interior.npy'))
 r['mixSeparate']=.8*r['evaJoint']+.2*r['separate']
 t=y[test];p=pages[test]
 for name,q in r.items():
  assert np.allclose(q.sum(1),1)
  order=(-q).argsort(1);hit=order[:,0]==t
  loss=-np.log2(q[np.arange(len(t)),t]);top=(order[:,:3]==t[:,None]).any(1)
  for page in ['all',*focus]:
   w=(p==page) if page!='all' else np.ones(len(p),bool)
   vals=[scope,name,page,w.sum(),hit[w].sum(),hit[w].mean(),top[w].mean(),loss[w].mean()]
   results.append(vals)
   if page=='all' and not name[-1].isdigit():print(*vals[:5],*np.round(vals[5:],5))
  if not name[-1].isdigit():
   for i,j in enumerate(np.where(test)[0]):
    cases.append([scope,name,p[i],a['words'][j],a['I'][j],*C[j],abc[order[i,0]],q[i,order[i,0]],loss[i]])
 for left,right in [('linear','joint'),('separate','joint'),('evaLinear','evaJoint'),('EVA','mix'),('EVA','joint'),('evaJoint','separate'),('evaJoint','mixSeparate'),('evaJoint','interior')]:
  u,v=[r[m].argmax(1)==t for m in (left,right)]
  for page in ['all',*focus]:
   w=(p==page) if page!='all' else np.ones(len(p),bool)
   changes.append([scope,page,left,right,sum(~u&v&w),sum(u&~v&w)])
save('scores','train model page n hits accuracy top3 bits',results)
save('cases','train model page word localID left actual right predicted confidence bits',cases)
save('changes','train page before after gains losses',changes)
