"""Use only repeated full forms corroborated on the same line by all transcriptions."""
from repeat import scan
from grid import *
def loops():
    record=defaultdict(lambda:defaultdict(set))
    for mode in ('ZL','IT','ZL+'):
        for q,b,p,l,i,w,u,v,r,s in tokens(mode):
            if w==v:
                record[w][mode].add(l)
    out=[]
    for p in ROWS:
        for e in E:
            w=p+e;src=record[w]
            d={m:src[m] for m in ['ZL','IT','ZL+']}
            common=set.intersection(*d.values())
            n=lambda z:len({re.match('f[0-9]+|fRos',s)[0]for s in z})
            out.append(dict(eva=w,**{m:n(z)for m,z in d.items()},common=n(common),loci=' '.join(sorted(common))))
    save('loops.tsv',out)
    return out
if __name__=='__main__':
    forms=loops()
    corp=books()
    runs=[]
    for threshold in [1,2,3]:
        pairs={(r['eva'],r['eva']) for r in forms if r['common']>=threshold}
        print(threshold,len(pairs),pairs,flush=True)
        for cat,seq in corp.items():
            for step in (1,-1):
                ans=scan(cat,seq,step,pairs)
                runs.append(dict(threshold=threshold,ndoubles=len(pairs),**ans))
    save('robust.tsv',runs)
