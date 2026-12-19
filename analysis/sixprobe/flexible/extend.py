"""Global maxima over all 18P5 extensions per partial key. Run after enumerate_keys.py."""
from enumerate_keys import OUT, SEEDS, setup, alpha, name, rows, flat, P, top, decode, write_tsv
from collections import defaultdict
from itertools import permutations
import csv
import json

MORE=('ch','l','sh','in','ckh')


def maximize(key,group,bank):
    buckets=defaultdict(list)
    for w in group:
        unknown=tuple(t for t in MORE if t in w)
        buckets[unknown].append(w)
    assert set(buckets)=={(),('ch',),('l',),('sh',),('in',),('ch','l'),('ch','ckh')}
    free=sorted(set(alpha)-set(key.values()))
    def weights(symbols,values):
        k={**key,**dict(zip(symbols,values))}
        valid=[w for w in buckets[symbols] if decode(w,k) in bank]
        return sum(group[w] for w in valid),len(valid)
    fixed=weights((),())
    def table(symbols):
        return {v:weights(symbols,v) for v in permutations(free,len(symbols))}
    together=table(('ch','l'))
    ch,ell,sh,ins=[table((s,)) for s in MORE[:4]]
    pair=table(('ch','ckh'))
    base={(c,l):tuple(map(sum, zip(fixed,cl,ch[c,],ell[l,]))) for (c,l),cl in together.items()}
    assert len(free)==18
    best=(-1,-1)
    most=(-1,-1)
    for c,l,s,i,x in permutations(free,5):
        a,b=base[c,l]
        u,v=sh[s,]
        e,f=ins[i,]
        g,h=pair[c,x]
        n=a+u+e+g
        m=b+v+f+h
        if (n,m)>best:
            best=(n,m)
            wordkey=(c,l,s,i,x)
        if (m,n)>most:
            most=(m,n)
            typekey=(c,l,s,i,x)
    for mode,(n,m),values in [('tokens',best,wordkey),('types',most[::-1],typekey)]:
        k={**key,**dict(zip(MORE,values))}
        assert len(set(k.values()))==len(k)==16
        good=[w for w in group if decode(w,k) in bank]
        assert (n,m)==(sum(group[w] for w in good),len(good))
        yield [mode,n,m,*values,','.join(name(w) for w in group if w not in good)]


def main():
    parts=list(map(rows,json.loads(P.read_text())))
    group=top(flat(parts[0])+flat(parts[1]))
    bank=set(sum(setup(),[]))
    with (OUT/'keys.tsv').open(encoding='utf8') as file:
        entries=list(csv.DictReader(file,delimiter='\t'))
    output=[]
    for row in entries:
        symbols={t for w in group if name(w) in SEEDS for t in w}
        key={t:row[t] for t in symbols}
        assert len(key)==11
        for line in maximize(key,group,bank):
            output.append([row['id'],*line])
            print(row['id'],line[:3],flush=True)
    write_tsv('extensions.tsv',['id','optimize','tokens','types',*MORE,'missed'],output)
    print(sum(group.values()),len(group))


if __name__=='__main__':
    main()
