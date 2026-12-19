from data import *
from tests import col,read
w,m=read('');i,j=np.where(m);ex=dict(np.load(P/'check.npz'));a=np.isin(pages[ex['i']],['f103v','f108r','f115v'])
rows=[]
for g,L,J,U in [('focus',col('id')[i],j,w[i,j,0].real)]+[(s,*[ex[k][flag] for k in ('i','j','u')]) for s,flag in [('T',a),('other',~a)]]:
 idx=np.unique(L);raw=np.zeros_like(X,dtype=float);mask=np.zeros_like(X,dtype=bool)
 for p in np.unique(pages[L]):
  h=pages[L]==p;raw[L[h],J[h]]=U[h]-U[h].mean();mask[L[h],J[h]]=True
 raw=raw[idx];mask=mask[idx]
 rng=np.random.default_rng(105);boots=rng.integers(len(idx),size=(4000,len(idx)))
 vals=[]
 for k in range(1,17):
  hit=mask[:,:-k]&mask[:,k:];u=raw[:,:-k]*raw[:,k:]
  total=hit.sum(1);summed=u.sum(1)
  v=summed[boots].sum(1)/total[boots].sum(1);vals.append(np.r_[summed.sum()/total.sum(),v])
  rows.append([g,str(k),total.sum(),vals[-1][0],*np.percentile(v,[2.5,97.5])])
 delta=vals[5]-.5*(vals[4]+vals[6])
 rows.append([g,'6-vs-5,7','-',delta[0],*np.percentile(delta[1:],[2.5,97.5])])
save('lagContrast','group lag pairs mean low high',rows)
