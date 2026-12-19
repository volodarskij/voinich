import csv
from collections import Counter
import numpy as np
from measure import write
rr=list(csv.DictReader(open('measurements.tsv'),delimiter='\t'))
N=len(rr)
def field(k,t=str):return np.array([t(r[k]) for r in rr])
pa=field('page'); pages=sorted(set(pa)-{'f108v'})
test=pa!='f108v'; da=field('da',int)>0
hand=field('hand'); last=field('atlast',int)>0
exact=field('word')=='dam'
height=field('attach',float)
high=height>=.66666
good=(field('fit',float)>=.5)&(field('bridge',float)>=.5)
loops=[field('loop'+str(t),float)>0 for t in (25,35,45)]
seq=field('end'); term=np.array([s[-1] for s in seq])
V=np.load('bins.npy');A=np.load('after_a.npy')
out=[dict(id=r['id'],word=r['word'],high=int(h),good=int(g)) for r,h,g in zip(rr,high,good)]
def classify(name,arr,lab,keys):
 X=arr.reshape(len(arr),-1)
 pred=np.full(len(arr),'',dtype='<U3')
 for p in sorted(set(pa)):
  ix=np.where(pa==p)[0]
  cnt=Counter(lab[ix])
  if min(cnt[k] for k in keys)<2:continue
  D=[]
  for k in keys:
   x=X[ix]
   members=(lab[ix]==k)[:,None]
   delta=(x*cnt[k] - x[members[:,0]].sum(axis=0))/(cnt[k]-members)
   d=np.sqrt(np.mean(delta**2,axis=1))
   D.append(d)
   for i,v in zip(ix,d):out[i][name+'_'+k]=v
  pred[ix]=np.array(list(keys))[np.argmin(D,axis=0)]
 for i,val in enumerate(pred):out[i][name]=val
 return pred
def sub(name,arr,lab,keys):
 C=classify(name,arr,lab,keys)
 for e in list(keys)+(['m'] if 'm' not in keys else []):
  q=(lab==e)&test&(C!='')
  hits=' '.join(k+' '+str(sum(q&(C==k))) for k in keys)
  s=dict(model=name,original=e,n=sum(q),byclass=hits)
  if e=='m':
   s['da']=' '.join(k+' '+str(sum(q&da&(C==k))) for k in keys)
   s['exact']=' '.join(k+' '+str(sum(q&exact&(C==k))) for k in keys)
   s['last']=' '.join(k+' '+str(sum(q&last&(C==k))) for k in keys)
  print(name,e,sum(q),hits,s.get('da',''),s.get('exact',''),s.get('last',''))
 return C
def aggregate():
 names=list(dict.fromkeys(k for x in out for k in x))
 write('distances.tsv',[{k:r.get(k,'') for k in names} for r in out])
 select=[('pilot',~test),('test',test),('test_good',test&good),('da',test&da),('not_da',test&~da),('dam',test&exact),('atlast',test&last),('inner',test&~last)]
 select+=[('hand'+h,test&(hand==h)) for h in sorted(set(hand))]
 select+=[(p,pa==p) for p in pages]
 stats=[]
 for name,u in select:
  for e in ['m','r','n','in','iin','l']:
   q=u&((seq==e) if len(e)>1 else (term==e))
   if not sum(q):continue
   r=dict(subset=name,end=e,N=int(sum(q)),median_height=float(np.median(height[q])),high=int(sum(q&high)),closed25=int(sum(q&loops[0])),closed35=int(sum(q&loops[1])),closed45=int(sum(q&loops[2])))
   for k in ['all4','all5','three','sm_rn','sm_rm','md_rm','lg_rm','lg_all','lg_own']:
    r[k]=' '.join(t+'='+str(n) for t,n in sorted(Counter(out[i][k] or 'NA' for i in np.where(q)[0]).items()))
   stats.append(r)
 write('summary.tsv',stats)
if __name__=='__main__':
 sub('all4',A[:,:,:10],seq,['r','in','iin','l'])
 sub('all5',A[:,:,:10],seq,['r','in','iin','l','m'])
 sub('three',A[:,:,:10],seq,['r','in','iin'])
 sub('rd',A[:,:,:10],seq,['r','iin'])
 sub('pairs',A[:,:,:10],seq,['in','iin'])
 for title,X in [('sm',V[:,6:10,:3]),('md',V[:,5:10,:4]),('lg',V[:,:10,:]),('top',V[:,:6,:])]:
  for testname,ks in [('rn','rn'),('rm','rm'),('all','rnl'),('own','rnlm')]:
   sub(title+'_'+testname,X,term,ks)
 aggregate()
