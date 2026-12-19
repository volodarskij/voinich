"""Exploratory exact ranks in context and in narrow line windows."""
from score import *
def matched(a,row):
 w=row['eva']
 return {'A1':True,'A2':w.endswith('or'),'A3':w.startswith('sh'),'A4':w.endswith('ey'),
         'C1':'ot' in w and w.count('t')==1,'C2':w.endswith('iin')}[a]
def rank(test,arrays):
 s=np.array([0.])
 for a in arrays[:-1]:s=(s[:,None]+a[None,:]).ravel()
 g=np.sort(arrays[-1])
 return int(np.sum(np.searchsorted(g,test-s,side='right'))),len(g)*len(s)
def exact():
 rows=load(base/'measures.tsv')
 target=load(base/'targets.tsv')
 groups=defaultdict(list)
 for r in rows: groups[r['mode'],r['ch'],r['page']].append(r)
 ret=[];localref=[]
 for mode in modes:
  trainmode='standard' if mode=='boxes' else mode
  T={r['role']:r for r in target if r['mode']==mode}
  for src,dstkey,num in [('A','B',4),('C','D',2)]:
   sample=[];conds=[];lines=[];score=0.
   for i in range(1,num+1):
    a,b=T[src+str(i)],T[dstkey+str(i)]
    x,y=np.array(values(a)),np.array(values(b))
    ch=a['ch']
    ctrls=[r for r in groups[trainmode,ch,b['page']] if ch!='r' or r['final']==b['final']]
    ctrl=np.array([values(r) for r in ctrls])
    ii,jj=np.triu_indices(len(ctrl),1)
    scale=tol(med(dst(ctrl[ii],ctrl[jj])))
    d=dst(x,ctrl)/scale
    dt=dst(x,y)/scale
    score+=np.mean(dt)
    ref=np.mean(d,axis=1)
    sample.append(ref)
    conds.append(ref[[matched(a['role'],r) for r in ctrls]])
    lines.append(np.array([int(r['word'].split('.')[1]) for r in ctrls]))
   for test,arr in [('all',sample),('context',conds)]:
    hit,n=rank(score,arr)
    ret.append(dict(mode=mode,pair=src+dstkey,selection=test,counts=','.join(str(len(a)) for a in arr),closer=hit,total=n,fraction=rounded(hit/n) if n else 'NA'))
   for width in [1,3]:
    counts=[]
    for lo in range(1,1+max(max(x) for x in lines)):
     # Minimum line index in this tuple equals lo. Remove all later-only tuples.
     def window(beg):
      return rank(score,[v[(l>=beg)&(l<lo+width)] for v,l in zip(sample,lines)])
     a,bn=window(lo);c,d=window(lo+1)
     if bn>d:counts.append((a-c,bn-d))
    hit=sum(a for a,n in counts);n=sum(n for a,n in counts)
    ret.append(dict(mode=mode,pair=src+dstkey,selection='span'+str(width),counts=str(len(counts))+' starts',closer=hit,total=n,fraction=rounded(hit/n) if n else 'NA'))
  for pg in ['f66r','f114v']:
   for end in ['iin','daiin']:
    g=np.array([float(r['reach']) for r in groups[trainmode,'n',pg] if r['eva'].endswith(end)])
    localref.append(dict(mode=mode,page=pg,end=end,n=len(g),low=rounded(np.percentile(g,25)),median=rounded(med(g)),high=rounded(np.percentile(g,75)),C2=rounded(float(T['C2']['reach'])),D2=rounded(float(T['D2']['reach'])),pct_C2=rounded(np.mean(g<=float(T['C2']['reach']))),pct_D2=rounded(np.mean(g<=float(T['D2']['reach'])))))
 write(base/'exact.tsv',ret)
 write(base/'local_n.tsv',localref)
if __name__=='__main__':exact()
