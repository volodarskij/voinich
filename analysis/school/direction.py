"""Look for preferential within-page convergence. See DIRECTION.md."""
import csv
from collections import defaultdict, Counter
import numpy as np
from repertoire import BASE, META, record, write

INK=BASE.parent/'stage38/ink'
GLYPHS=('o','a','d','y','ch')
data=defaultdict(list)
hand={}
sheets=defaultdict(set)
for path,src in [(INK,'all'),(INK,'extra'),(BASE/'motor','h1')]:
    with (path/(src+'.npz')).open('rb') as f:
        X=np.load(f)['x']
    with (path/(src+('_boxes' if src=='h1' else '')+'.tsv')).open() as f:
        for r,v in zip(csv.DictReader(f,delimiter='\t'),X,strict=True):
            p,s=r['p'],r['sheet']
            if META[p].get('I')!='H' or (s[0] not in 'ABCDEFG' and s not in ('H1','Q2')):continue
            assert hand.setdefault(s,r['hand'])==r['hand']
            assert r['tier']=='T1' and r['g'] in GLYPHS
            sheets[s].add(p)
            data[s,p,(r['pre'],r['g'],r['post'])].append((int(r['ix']),v[:114].astype(float)))


def splitnorm(x):
    return np.stack([.5*np.square(x[...,:78]).sum(-1),.5*np.square(x[...,78:]).sum(-1)],-1)


def scores(x,protos):
    # x: (...,4,114); protos: (...,3,114)
    d=splitnorm(x[...,None,:]-protos[...,None,:,:])
    avg=d[...,:2,:,:].mean(-3)-d[...,2:,:,:].mean(-3)
    score=1.5*(avg-avg.mean(-2,keepdims=True))
    within=splitnorm(x[...,0,:]-x[...,1,:])-splitnorm(x[...,2,:]-x[...,3,:])
    return score,within


def aggregate(rows):
    by=defaultdict(list)
    for p,s in rows:
        by[p].append(s)
    return np.mean([np.mean(group,axis=0) for group in by.values()],axis=0)


def main():
    grouped=defaultdict(list)
    others={h:sorted(set(hand.values())-{h}) for h in set(hand.values())}
    assert sorted(others)==['1','2','3','5']
    pool=defaultdict(list)
    for (s,p,k),items in data.items():
        pool[hand[s],k].append((s,np.array([a for _,a in sorted(items,key=lambda t:t[0])])))
    for (s,p,k),items in sorted(data.items()):
        if len(items)<4:continue
        samples=np.array([a for _,a in sorted(items,key=lambda t:t[0])])
        x=samples[[0,1,-2,-1]]
        refs=[]
        donors=None
        for h in others[hand[s]]:
            sheets_d=defaultdict(list)
            copies=[]
            for b,arr in pool[h,k]:
                if b[0]!=s[0]:
                    sheets_d[b].append(arr.mean(0))
                    copies.append(arr)
            if not copies:break
            if h=='2':
                donors=np.concatenate(copies)
            refs.append(np.mean([np.mean(v,axis=0) for v in sheets_d.values()],axis=0))
        if len(refs)<3:continue
        refs=np.stack(refs)
        score,within=scores(x,refs)
        assert np.allclose(scores(x[::-1],refs)[0],-score)
        for h,d in zip(others[hand[s]],score):
            record('sequence_cells',block=s,page=p,hand=hand[s],pre=k[0],glyph=k[1],post=k[2],n=len(items),
                   donor=h,contour=d[0],grid=d[1],within_contour=within[0],within_grid=within[1])
        grouped[s].append((p,score,within,x,refs,donors))
    allstats=defaultdict(list)
    for s,grp in sorted(grouped.items()):
        score=aggregate([(r[0],r[1]) for r in grp])
        within=aggregate([(r[0],r[2]) for r in grp])
        for h,d in zip(others[hand[s]],score):
            record('sequence',block=s,hand=hand[s],donor=h,cells=len(grp),pages=len(set(r[0] for r in grp)),
                   contour=d[0],grid=d[1],within_contour=within[0],within_grid=within[1])
            allstats[hand[s],h].append(np.r_[d,within])
    for (h,o),v in sorted(allstats.items()):
        d=np.mean(v,axis=0)
        record('sequence_summary',hand=h,donor=o,blocks=len(v),contour=d[0],grid=d[1],
               within_contour=d[2],within_grid=d[3])
    rng=np.random.default_rng(411175)
    for rate in (0.,.25,1.):
        n=500
        good=[]
        for s in ('F1','H1'):
            calls=[]
            for p,_,_,x,refs,sample in grouped[s]:
                sim=x[rng.random((n,4)).argsort(axis=1)]
                pick=rng.random(n)<rate
                sim[pick,2:]=sample[rng.integers(len(sample),size=(pick.sum(),2))]
                calls.append((p,scores(sim,refs)[0]))
            est=aggregate(calls)
            pos=others['5'].index('2')
            good.append((est[:,pos,:]>np.delete(est,pos,axis=1).max(axis=1)))
        passed=good[0]&good[1]
        record('sequence_power',fraction=rate,n=n,contour=int(passed[:,0].sum()),grid=int(passed[:,1].sum()),
               both=int(passed.all(axis=1).sum()),F1=int(good[0].all(axis=1).sum()),H1=int(good[1].all(axis=1).sum()))
    write()


if __name__=='__main__':
    main()
