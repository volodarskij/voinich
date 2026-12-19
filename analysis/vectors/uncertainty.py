from train import *
rng=np.random.default_rng(42)
lines=np.array([v.split('.w')[0] for v in a['words'][test]])
p=pages[test];t=y[test]
# Sample lines within page. Keep all predictions on one line together.
blocks=np.unique(lines)
print('lines',len(blocks))
groups=[np.where(np.char.startswith(blocks,page+'.'))[0] for page in focus]
draw=np.hstack([rng.choice(g,(5000,len(g))) for g in groups])
rows=[]
for scope in ['T','all']:
 r=dict(np.load(P/(scope+'.npz')))
 r['interior']=np.load(P/(scope+'_interior.npy'))
 r['mixSeparate']=.8*r['evaJoint']+.2*r['separate']
 for baseline,alt in [('linear','separate'),('separate','joint'),('evaJoint','separate'),('evaJoint','interior'),('evaJoint','mix'),('evaJoint','mixSeparate')]:
  u,v=r[baseline],r[alt]
  gain=(v.argmax(1)==t).astype(float)-(u.argmax(1)==t)
  b=np.log2(v[np.arange(len(t)),t]/u[np.arange(len(t)),t])
  a1=np.array([[sum(lines==l),gain[lines==l].sum(),b[lines==l].sum()] for l in blocks])
  ns,h,loss=a1[draw].sum(1).T
  rows.append([scope,baseline,alt,len(blocks),gain.mean(),*np.percentile(h/ns,[2.5,97.5]),b.mean(),*np.percentile(loss/ns,[2.5,97.5])])
save('uncertainty','scope baseline alternative lines accuracyGain low high bitSaving lowBits highBits',rows)
