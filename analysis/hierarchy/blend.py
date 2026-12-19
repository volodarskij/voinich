from evaluate import *
# Outer codebooks are fixed. Inner labels are held out during count estimation.
def pred(v,train,test):
 a,b=v[ids-1].astype(int),v[ids+1].astype(int)
 def counts(keys):
  _,ix=np.unique(keys,return_inverse=True)
  c=np.zeros((ix.max()+1,len(abc)))
  np.add.at(c,(ix[train],y[train]),1)
  return c[ix[test]]
 base=np.bincount(y[train],minlength=len(abc))+.5;base/=base.sum()
 sides=counts(a)+counts(b);pair=counts(a*10000+b)
 q=(sides+12*base)/(sides.sum(1,keepdims=True)+12)
 return (pair+8*q)/(pair.sum(1,keepdims=True)+8)
EVA=allpred[0,'EVA'][0];out=[];weights=[]
for sizes in [(128,), (64,96,128,256)]:
 name='flat128' if len(sizes)==1 else 'multi'
 optical=np.mean([allpred[k,'flat'] for k in sizes],axis=(0,1))
 blend=np.zeros_like(optical)
 for page in np.unique(pages):
  test=pages[ids]==page
  vs=[np.load(P/f'codes{rep}.npz')[page+'flat'+str(k)] for rep in range(3) for k in sizes]
  assert np.allclose(optical[test],np.mean([pred(v,~test,test) for v in vs],0))
  losses=[];ws=np.arange(101)/100
  for inner in np.unique(pages[ids][~test]):
   val=pages[ids]==inner;tr=~(test|val)
   a=pred(code,tr,val);b=np.mean([pred(v,tr,val) for v in vs],0)
   losses.append([metrics((1-w)*a+w*b,y[val])[1]*val.sum() for w in ws])
  w=ws[np.sum(losses,0).argmin()]
  blend[test]=(1-w)*EVA[test]+w*optical[test]
  weights.append([name,page,w])
 for model,Q in [('EVA',EVA),('visual',optical),('mix20',.8*EVA+.2*optical),('adaptive',blend)]:
  for p in ['all',*np.unique(pages)]:
   t=pages[ids]==p if p!='all' else np.ones(len(ids),bool)
   b=EVA[t].argmax(1)==y[t];a=Q[t].argmax(1)==y[t]
   out.append([name,model,p,t.sum(),a.sum(),*metrics(Q[t],y[t]),sum(a&~b),sum(b&~a)])
save('blend','codes model page n hits accuracy bits gained lost',out)
save('weights','codes page opticalShare',weights)
