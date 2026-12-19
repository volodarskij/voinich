"""Independently verify necessary conditions using certified repeat counts in dictionaries."""
from grid import *
from mesh import matching
from itertools import permutations
def scan(cat,seq,step,pairs,expected=None):
    vocab=set(w for _,s in seq for w in s if w!='#')
    doubled={a for _,s in seq for a,b in zip(s,s[1:]) if a==b!='#'}
    d=bases(vocab,step)
    se={a:{b for b in t if (a+b)[::step] in doubled} for a,t in d.items()}
    active=[e for e in E if any((p+e,p+e) in pairs for p in ROWS)]
    masks={e:[i for i,p in enumerate(ROWS) if (p+e,p+e) in pairs] for e in active}
    stats=Counter()
    for model in ['four','silent']:
        size=4 if model=='four' else 2
        lower=[sum(any(j%size==i for j in v)for v in masks.values()) for i in range(size)]
        allow=[[s for s in d if len(se[s])>=n] for n in lower]
        stats[model+'_bases']=len(allow[0])
        def extend(selected,common):
            n=len(selected)
            if n==size:
                stats[model+'_fit']+=1
                ids={x:i for i,x in enumerate(sorted(common))}
                feasible={}
                for e,required in masks.items():
                    opts=common.intersection(*(se[selected[i%size]]for i in required))
                    if not opts:return
                    feasible[e]=sum(1<<ids[x]for x in opts)
                if len(matching(feasible))==len(feasible):
                    stats[model+'_ok']+=1
                    if expected and tuple(selected)==expected:stats['planted']+=1
                return
            for b in allow[n]:
                if b in selected:continue
                h=d[b] if not n else common & d[b]
                if len(h)<16 or len(se[b]&h)<lower[n]:continue
                if any(len(se[v]&h)<lower[ix] for ix,v in enumerate(selected)):continue
                extend(selected+[b],h)
        extend([],None)
    return dict(bank=cat,step=step,doubled=len(doubled),**{k:stats[k]for k in 'four_bases four_fit four_ok silent_bases silent_fit silent_ok planted'.split()})
def test(pairs,step):
    x=('ab','cd','xab','xcd')
    e={j:chr(97+i)+'z' for i,j in enumerate(E)}
    decode={p+k:(a+e[k])[::step] for a,p in zip(x,ROWS) for k in e}
    body=[item for w in decode.values() for item in (w,'#')]
    for u,v in pairs:body.extend([decode[u],decode[v],'#'])
    try1=scan('planted',[('x',body)],step,pairs,x)
    assert try1['planted']==1 and try1['four_ok']>=1
    assert len({*decode.values()})==64
    return try1
if __name__=='__main__':
    vis,pairs=data()
    out=[test(pairs,s) for s in (1,-1)]
    for cat,seq in books().items():
        out.extend(scan(cat,seq,s,pairs)for s in (1,-1))
    save('repeat.tsv',out)
