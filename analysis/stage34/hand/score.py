"""Cross-bifolium checks, local references and same-page target ranks."""
from acquire import *
from measure import letters, modes
import numpy as np
from collections import defaultdict
def values(r):
 return [np.log(float(r['aspect'])),float(r['reach'])]+[np.sqrt(float(r['z'+str(i)])) for i in range(16)]
def dst(x,y):
 d=np.abs(x-y)
 return np.concatenate([d[...,:2],np.linalg.norm(d[...,2:],axis=-1,keepdims=True)],axis=-1)
def med(arr):
 return np.median(arr,axis=0)
def tol(x):return np.maximum(np.array([.01,.01,.01]),x)
def near(x,train,which):
 centers={h:med([med(g) for p,g in train.items() if fol(p)['hand']==h]) for h in '35'}
 scale=tol(med([med(dst(g,med(g))) for g in train.values()]))
 def distance(c):
  d=dst(x,centers[c])/scale
  if which=='shape':return np.mean(d,axis=-1)
  if which=='aspect':return d[...,0]
  return d[...,1]
 return np.where(distance('3')<distance('5'),'3','5')
def rounded(x):
 return round(float(x),5)
def check():
 rows=load(base/'measures.tsv')
 target=load(base/'targets.tsv')
 groups=defaultdict(list)
 for r in rows: groups[r['mode'],r['ch'],r['page']].append(r)
 pooled=[];scores=[];test=[]; individual=[]; summary=[]
 for mode in modes:
  trainmode='standard' if mode=='boxes' else mode
  T={r['role']:r for r in target if r['mode']==mode}
  refs={}
  for ch in letters:
   ref={p:np.array([values(r) for r in groups[trainmode,ch,p]]) for p in controls+local if groups[trainmode,ch,p]}
   refs[ch]=ref
   for feat in ['shape']+(['reach'] if ch=='n' else ['aspect'] if ch in ('k','t') else []):
    valid=[]
    for p,g in ref.items():
     if mode=='boxes':continue
     f=fol(p); hand=f['hand']
     train={s:z for s,z in ref.items() if s in controls and fol(s)['bifolio']!=f['bifolio']}
     called=near(g,train,feat)
     pg=str(near(med(g),train,feat))
     raw=np.mean(called==hand)
     if p in controls:valid.append((hand,raw,int(pg==hand)))
     scores.append(dict(mode=mode,ch=ch,feature=feat,page=p,role='held_out' if p in controls else 'local',hand=hand,bif=f['bifolio'],n=len(g),aspect=rounded(np.median(np.exp(g[:,0]))),reach=rounded(np.median(g[:,1])),class_median=pg,frac_individual_correct=rounded(raw)))
    if valid:
     ba=[np.mean([np.mean([a[i] for a in valid if a[0]==h]) for h in '35']) for i in (1,2)]
     pooled.append(dict(mode=mode,ch=ch,feature=feat,n_pages=len(valid),acc_single=rounded(ba[0]),acc_page=rounded(ba[1])))
    for label,r in T.items():
     if r['ch']!=ch:continue
     x=np.array(values(r))
     tr={p:z for p,z in ref.items() if p in controls and fol(p)['bifolio']!=r['bif']}
     pred=str(near(x,tr,feat))
     test.append(dict(mode=mode,ch=ch,feature=feat,id=label,page=r['page'],aspect=r['aspect'],reach=r['reach'],nearest=pred))
  for src,dstkey,num in [('A','B',4),('C','D',2)]:
   rng=np.random.default_rng(451601)
   sample=np.zeros(100000);score=0.
   for i in range(1,num+1):
    a,b=T[src+str(i)],T[dstkey+str(i)]
    x,y=np.array(values(a)),np.array(values(b))
    ch=a['ch']; assert ch==b['ch']
    ctrl=np.array([values(r) for r in groups[trainmode,ch,b['page']] if ch!='r' or r['final']==b['final']])
    ii,jj=np.triu_indices(len(ctrl),1)
    scale=tol(med(dst(ctrl[ii],ctrl[jj])))
    d=dst(x,ctrl)/scale
    dt=dst(x,y)/scale
    actual=np.mean(dt)
    ref=np.mean(d,axis=1)
    score+=actual
    sample+=rng.choice(ref,size=len(sample))
    individual.append(dict(mode=mode,id1=a['role'],id2=b['role'],ch=ch,n=len(ref),distance=rounded(actual),rank_0to1=rounded(np.mean(ref<=actual)),geometric_rank=rounded(np.mean(d[:,:2].sum(axis=1)<=dt[:2].sum())),grid_rank=rounded(np.mean(d[:,2]<=dt[2]))))
   summary.append(dict(mode=mode,pair=src+dstkey,score=rounded(score/num),ref_median=rounded(np.median(sample)/num),rank_0to1=rounded(np.mean(sample<=score))))
 for name,tab in [('validation',pooled),('pages',scores),('prediction',test),('individual',individual),('ranks',summary)]:write(base/(name+'.tsv'),tab)
if __name__=='__main__':check()
