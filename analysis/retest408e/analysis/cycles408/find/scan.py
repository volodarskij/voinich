"""Full-text-free search of the 204 green-channel fields. No text boxes on search images."""
import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
from match import *
from concurrent.futures import ProcessPoolExecutor
def init():
    global bank,models
    bank=prototype(['c','Y','Q'])
    models={m:templates(bank,m) for m in (0,1)}
def go(page):
    image=field(page)
    counts=[];singles=defaultdict(list);pairs=defaultdict(list)
    for cut in CUTS:
        a=objects(image,cut)
        counts.append([page,cut,len(a),int(adjust('c',a).sum()),int(adjust('Q',a).sum())])
        good=adjust('Y',a)|adjust('Q',a)
        ids=np.flatnonzero(good);a=a[ids]
        extra=surrounding(image,a)
        for mir,model in models.items():
            raw=getscore(a,model)
            ctx=.4*raw+.6*getscore(extra,model)
            for view,v in [('ctx',ctx),('core',raw)]:
                tag=(view,mir)
                picks=matches(page,cut,a,v,bank,k=32)
                if view=='ctx':
                    ok=(a[:,2]>=11.5)&(a[:,2]<=22)
                    z=matches(page,cut,a[ok],v[ok,1:2],['Y'],k=32) if ok.any() else []
                    idx=np.flatnonzero(ok)
                    picks.extend(('pY',page,cut,idx[q[3]],*q[4:]) for q in z)
                for q in picks:
                    if q[0]=='c' or (view=='ctx' and q[0]=='Q'):continue
                    singles[tag].append([*q[:3],ids[q[3]],*q[4:]])
                for physical in ([True,False] if view=='ctx' else [False]):
                    val=getpairs(page,cut,a,v,mir,64,physical=physical)
                    for q in val:pairs[tag].append([*q[:3],ids[q[3]],ids[q[4]],*q[5:]])
                    limit=.891344 if view=='ctx' else .920433
                    for typ in set(q[0] for q in val):
                        chosen=[q[5] for q in val if q[0]==typ]
                        assert len(chosen)<64 or min(chosen)<limit,(page,typ,limit)
    out=[];rel=[]
    for key,k in singles.items():
        out.extend([*key,*clean(t)] for t in prune(k,False,16))
    for key,k in pairs.items():
        kept=list(prune(k,True,40))
        cnt=Counter(q[0] for q in kept)
        for tag,n in cnt.items():
            threshold=.891344 if key[0]=='ctx' else .920433
            assert n<40 or min(q[5] for q in kept if q[0]==tag)<threshold
        rel.extend([*key,*clean(t)] for t in kept)
    return counts,out,rel
def main():
    ts=time.monotonic();counts=[];singles=[];pairs=[]
    order=sorted(images)
    with ProcessPoolExecutor(max_workers=min(5,os.cpu_count() or 2),initializer=init) as p:
        for i,(a,b,c) in enumerate(p.map(go,order,chunksize=1),1):
            counts+=a;singles+=b;pairs+=c
            if i%10==0 or i==len(order):print('%d photos in %.1f'%(i,time.monotonic()-ts),len(singles),len(pairs),flush=True)
    table('count','page cut total small large',counts)
    table('singles','mode mirror '+single_head,singles)
    table('pairs','mode mirror '+pair_head,pairs)
if __name__=='__main__':main()
