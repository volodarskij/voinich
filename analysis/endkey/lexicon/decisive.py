"""Find short conflicts among frequent, already forced readings."""
from narrow import *
def main():
    c=latin();freq,med,_=collect()
    groups=dict(datasets());keys=choices()
    train=groups['open56']
    words=sorted(train,key=lambda w:(-train[w],w))
    more=[]
    for label,bank in [('union',set(c)|set(freq)),('medieval',{w for w in med if med[w]})]:
        for ns in [6,7]:
            valid=[(i,k) for i,k in keys if all(ek.decode(w,k) in bank for w in SEEDS[:ns])]
            mask={w:sum(1<<j for j,(_,k) in enumerate(valid) if ek.decode(w,k) in bank) for w in words[:65]}
            for n in (2,3,4,5):
                for size in (1,4):
                    free=[w for w in words[:40] if len(w)>=size and mask[w]]
                    good=[]
                    for part in combinations(free,n):
                        if not ((1<<len(valid))-1):continue
                        hit=(1<<len(valid))-1
                        for w in part:hit&=mask[w]
                        if hit:continue
                        missing=[]
                        for skip in part:
                            h=(1<<len(valid))-1
                            for w in part:
                                if w!=skip:h&=mask[w]
                            missing.append(h.bit_count())
                        if min(missing)==0:continue
                        good.append((min(train[w] for w in part),sum(train[w] for w in part),part,missing))
                    if good:
                        lo,tot,z,miss=max(good)
                        bits=(1<<len(valid))-1
                        path=[]
                        for w in z:
                            bits&=mask[w];path.append(bits.bit_count())
                        one=[mask[w].bit_count() for w in z]
                        item=[label,ns,size,n,len(good),len(valid),','.join(ek.name(w) for w in z),','.join(str(train[w]) for w in z),','.join(map(str,one)),','.join(map(str,path)),','.join(map(str,miss))]
                        more.append(item);print(*item,flush=True)
    write('minimal.tsv','bank seeds min_len n count keys words occurrences separate successive omitted',more)
    data=json.loads((LEX / check.P).read_text())
    skip={a:words for group in data for par in group for a,words in par.items()}
    rare=['qokeeody','qokeody','qokeeodaiin','qokeedaiin','qokeedain']
    trans={v:{r.name:r for r in check.c.iv.read(v) if r.kind.startswith('P')} for v in ['ZL','IT']}
    examples=[]
    for w in rare:
        for a in sorted(set(skip)|trans['ZL'].keys()|trans['IT'].keys()):
            versions=[skip.get(a,[])]+[t[a].words if a in t else [] for t in trans.values()]
            if any(w in s for s in versions):
                x=[','.join(str(j+1) for j,t in enumerate(s) if t==w) or '-' for s in versions]
                examples.append([w,a,*x])
    write('lines.tsv','word line open56 ZL IT',examples)
if __name__=='__main__':main()
