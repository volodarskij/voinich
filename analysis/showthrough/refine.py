"""Refine patch registration on red channel and verify it on mismatched leaves."""
from contrast import *
def pair(ids):
    n,m=ids
    v=layers(f'f{m}v',2)[3]; r=layers(f'f{n}r',2)[1]
    pts=match(v,r)
    scores=[]; errs=[]
    for h in [0,1]:
        train=pts[pts[:,5]==h]; test=pts[pts[:,5]!=h]
        M=fit(train)
        if M is None: scores.append(0);continue
        err=np.linalg.norm(np.c_[test[:,:2],np.ones(len(test))]@M-test[:,2:4],axis=1)
        scores.append(int((err<=6).sum()))
        errs.extend(err[err<=6])
    model=fit(pts)
    if model is not None:
        err=np.linalg.norm(np.c_[pts[:,:2],np.ones(len(pts))]@model-pts[:,2:4],axis=1)
        good=err<=6
        model[2]*=STEP
        a=model.ravel().tolist()
        nn=int(good.sum())
    else:
        a=['']*6; nn=0
    med=round(np.median(errs)*STEP,2) if errs else ''
    return [n,m,len(pts),nn,*scores,med,int(min(scores)>=3 and sum(scores)>=10 and nn>=12),*a]
if __name__=='__main__':
    L=leaves()
    with ThreadPoolExecutor(4) as pool:
        for i in [0,1]:
            rows=list(pool.map(pair,zip(L,L[i:]+L[:i])))
            header='leaf verso patches inliers hold1 hold2 median_px use m00 m01 m10 m11 tx ty'.split()
            with (BASE/['refined.tsv','unrelated.tsv'][i]).open('w') as f:
                w=csv.writer(f,delimiter='\t',lineterminator='\n'); w.writerow(header); w.writerows(rows)
            print('accepted',sum(r[7] for r in rows),'of',len(rows))
            print('validated',sum(r[4]+r[5] for r in rows),'of',sum(r[2] for r in rows))
