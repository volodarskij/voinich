from tests import *
from itertools import product
def adjust(y,Z):
 return y-Z@np.linalg.lstsq(Z,y,rcond=None)[0]
def test(w,mask):
 rows=[];fill=[];scores=[];labels=[];Z=np.eye(4)[page];height=number/50
 for border in [0,8]:
  j=np.arange(mask.shape[1])
  ok=mask&(j>=border)&(j<L[:,None]-border)
  means=(w*ok[:,:,None]).sum(1)/np.maximum(ok.sum(1),1)[:,None]
  for mark,f in [('star','fill'),('near','nearFill')]:
   valid=(col(mark)>=0)&(ok.sum(1)>0)
   x=col(mark)[valid];y=means[valid]
   A=np.column_stack([Z,Z*height[:,None],L])[valid]
   for ctrl in [0,1]:
    if ctrl and sum(x!=first[valid])<5:continue
    B=np.column_stack([A,first[valid]]) if ctrl else A
    u=adjust(x,B);v=adjust(y,B)
    for k,key in enumerate(keys):
     s=np.zeros(n,complex);s[valid]=u*v[:,k]
     labels.append([border,mark,ctrl,key,sum(x),len(x)-sum(x),sum(x!=first[valid]),(s.sum()/(u@u)).real,(s.sum()/(u@u)).imag])
     scores.append(s)
   # Fill alternates; flip parity independently on each side.
   g=col(f);sel=(g>=0)&valid
   for k,key in enumerate(keys):
    diff=[]
    for p in range(4):
     m=sel&(page==p)
     diff.append(means[m&(g==1),k].mean()-means[m&(g==0),k].mean())
    vals=np.abs(np.array(list(product([-1,1],repeat=4)))@diff)
    fill.append([border,mark,key,sum(sel),np.mean(diff).real,np.mean(diff).imag,(vals>=vals[-1]-1e-12).mean()])
 G=np.stack(scores,1)
 flips=np.random.default_rng(227).choice([-1.,1.],(5000,n));flips[0]=1
 R=abs(flips@G)/np.sqrt((abs(G)**2).sum(0))
 for k,v in enumerate(labels):rows.append([*v,R[0,k],(R[:,k]>=R[0,k]-1e-10).mean(),(R.max(1)>=R[0,k]-1e-10).mean()])
 return rows,fill
if __name__=='__main__':
 for pref in ['','h_']:
  w,m=read(pref);r,f=test(w,m)
  save(pref+'stars','trim mark adjustParagraph feature yes no mismatches effectRe effectIm statistic p pMax',r)
  save(pref+'fill','trim mark feature n diffRe diffIm pExact',f)
  print(pref,min(r,key=lambda a:a[-1]),min(f,key=lambda a:a[-1]))
  print([v for v in r if v[1:4]==['star',0,'surprise']])
