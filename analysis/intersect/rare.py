"""When only the most stable doubles are retained, test the other attested bigrams too."""
from repeat import *
def cores():
    loc=defaultdict(lambda:defaultdict(set))
    codes={p+e for p in ROWS for e in E}
    for mode in ('ZL','IT','ZL+'):
        for q,b,p,l,i,w,u,v,r,s in tokens(mode):
            if w in codes and v in codes:loc[w,v][mode].add(l)
    out={}
    for pair,z in sorted(loc.items()):
        addresses=set.intersection(*(z[m] for m in ['ZL','IT','ZL+']))
        if len({re.match('f[0-9]+|fRos',s)[0]for s in addresses})>=3:out[pair]=addresses
    save('strong_edges.tsv',(dict(a=a,b=b,loci=' '.join(sorted(loc)))for (a,b),loc in out.items()))
    return out
def subsets(x):
    while x:
        s=x&-x;yield s.bit_length()-1;x-=s
def fit(seq,step,edges,model):
    vocab=set(w for _,s in seq for w in s if w!='#')
    adj=set((a,b) for _,s in seq for a,b in zip(s,s[1:]) if '#' not in [a,b])
    doubled={a for a,b in adj if a==b}
    d=bases(vocab,step)
    se={a:{b for b in t if (a+b)[::step] in doubled} for a,t in d.items()}
    active=[e for e in E if any((p+e,p+e) in edges for p in ROWS)]
    masks={e:[i for i,p in enumerate(ROWS) if (p+e,p+e) in edges] for e in active}
    size=4 if model=='four' else 2
    lower=[sum(any(j%size==i for j in v)for v in masks.values()) for i in range(size)]
    allow=[[s for s in d if len(se[s])>=n] for n in lower]
    def extend(selected,common):
        n=len(selected)
        if n==size:
            ids={x:i for i,x in enumerate(sorted(common))}
            feasible={}
            for e in E:
                opts=common.intersection(*(se[selected[i%size]]for i in masks.get(e,())))
                if not opts:return
                feasible[e]=sum(1<<ids[x]for x in opts)
            if len(matching(feasible))==len(E):
                yield selected,sorted(common),feasible
            return
        for b in allow[n]:
            if b in selected:continue
            h=d[b] if not n else common & d[b]
            if len(h)<16 or len(se[b]&h)<lower[n]:continue
            if any(len(se[v]&h)<lower[ix] for ix,v in enumerate(selected)):continue
            yield from extend(selected+[b],h)
    ix={p+e:(i%size,e) for i,p in enumerate(ROWS)for e in E}
    for base,suf,options in extend([],None):
        def word(w,x):
            j,t=ix[w];return (base[j]+suf[x])[::step]
        for direction in (1,-1):
            fail=[]
            for a,b in edges:
                if a==b:continue
                l=ix[a][1];r=ix[b][1]
                if not any((word(a,x),word(b,y))[::direction] in adj
                   for x in subsets(options[l])for y in subsets(options[r])if (l==r)==(x==y)):
                    fail.append(a+' '+b)
            yield dict(step=step,model=model,base=' '.join(b[::step]for b in base),
                       direction=direction,impossible=len(fail),example=' | '.join(fail[:5]))
if __name__=='__main__':
    edges=cores(); print(len(edges),sum(a==b for a,b in edges))
    choices=[r for r in read('robust.tsv') if r['threshold']=='3']
    groups=books();res=[]
    for r in choices:
        for model in ('four','silent'):
            if int(r[model+'_ok']):
                cases=list(fit(groups[r['bank']],int(r['step']),edges,model))
                assert len(cases)==2*int(r[model+'_ok'])
                res.extend(dict(bank=r['bank'],**x) for x in cases)
    print(len(res),min(r['impossible'] for r in res)); save('rare.tsv',res)
