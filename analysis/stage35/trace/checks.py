"""Exploratory controls. Use only interior templates to classify line ends."""
from matched import *
def get_pred(X,keys,mask,lab):
 out=np.full(N,'',dtype='U3')
 for p in pages:
  eligible=mask&(pa==p)
  if min((eligible&(lab==t)).sum() for t in keys)<2:continue
  Xp=X.reshape(N,-1)
  z=[]
  for t in keys:
   members=eligible&(lab==t)
   idx=pa==p
   d=(Xp[idx]*members.sum()-Xp[members].sum(axis=0))/(members.sum()-members[idx,None])
   z.append(np.mean(d**2,axis=1))
  out[idx]=np.array(list(keys))[np.argmin(z,axis=0)]
 return out
if __name__=='__main__':
 T=[]
 for model,X,keys,L in [('rn_small',V[:,6:10,:3],'rn',term),('rm_large',V[:,:10,:],'rm',term),('rm_crown',V[:,1:3,1:4],'rm',term),('rm_right',V[:,6:10,4],'rm',term),('rm_top',V[:,:6,:],'rm',term),('after_a',A[:,:,:10],['r','in','iin','l'],seq)]:
  for subset,training,testing in [('all',test,test),('inner_train',test&~last,test&last),('solid',test&solid,test&solid)]:
   preds=get_pred(X,keys,training,L)
   for e in (list(keys)+(['m'] if 'm' not in keys else [])):
    q=testing&(preds!='')&(L==e)
    counts={k:int((q&(preds==k)).sum()) for k in ('m','r','n','in','iin','l')}
    T.append(dict(model=model,subset=subset,actual=e,pages=len(set(pa[q])),N=int(q.sum()),**counts))
 write('checks.tsv',T)
 stable=(field('loop25',float)>0)&(field('loop35',float)>=.08)&(field('loop45',float)>0)
 for subtype,subset in [('all',test),('last',test&last),('interior',test&~last),('da',test&da),('other',test&~da)]:
  print(subtype,[(e,int(sum(subset&(term==e)&stable)),int(sum(subset&(term==e)))) for e in 'mrnl'])
