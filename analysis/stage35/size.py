from pairs import *
import math
def probe():
 data=load(D/'scores.tsv');pairs=load(D/'detail.tsv')
 rng=np.random.default_rng(358888)
 details=[]
 for side in ['L','R','LR']:
  for end in ['0','1']:
   rows=[a for a in data if a['end']==end and a['side']==side]
   n=sum(a['target']=='m' for a in rows)
   for t in T:
    ref=np.array([[float(a[k]) for k in T]for a in rows if a['target']==t])
    sim=ref[rng.integers(len(ref),size=(4999,n))].mean(axis=1).argmax(axis=1)
    details.append(dict(side=side,end=end,target=t,available=len(ref),drawn=n,**dict(zip(T,np.round(np.bincount(sim,minlength=4)/4999,4)))))
 write(D/'size.tsv',details)
 key=load(B/'control/graded.tsv')
 result=[]
 for source in ['german','base','all']:
  for mode in ['plain','random','style']:
   a=[r for r in key if r['source']==source and r['mode']==mode]
   for pred in ['decision','best','both']:
    c=Counter((r['hidden'],r[pred])for r in a)
    x=Counter(r['hidden']for r in a);y=Counter(r[pred]for r in a)
    mi=sum(v/16*math.log2(v*16/x[h]/y[u])for (h,u),v in c.items())
    z=sorted(r['hidden']for r in a)
    null=[]
    for _ in range(999):
     rng.shuffle(z)
     counts=Counter((h,r[pred])for h,r in zip(z,a))
     null.append(sum(v/16*math.log2(v*16/x[h]/y[u])for (h,u),v in counts.items()))
    result.append(dict(source=source,mode=mode,score=pred,n=len(a),observed=round(mi,4),shuffled=round(np.mean(null),4),excess=round(mi-np.mean(null),4)))
 write(B/'control/information.tsv',result)
if __name__=='__main__':probe()
