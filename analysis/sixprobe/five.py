"""Full five-column grids and an exact check allowing exceptions."""
from grid import check, LEX, json, defaultdict, Counter, load, ending4
from report import endings, tsv
from blocks import split

def forms(z):
    return (*endings(z),z[-1])

def full_rows(tails):
    """Stems with 4 or 5 endings. Factor order is fixed up to exchanging A,B."""
    bycode=defaultdict(list)
    for p,s in tails.items():
        for z in ending4(s):
            if len(set(endings(z)))==4:
                bycode[z].append(p)
    return bycode

def rankings(tails):
    groups=full_rows(tails)
    strict=[]
    free=[]
    best=0
    for z,pp in sorted(groups.items(),key=lambda item:-len(item[1])):
        strict.append((sum(z[-1] in tails[p] for p in pp),len(pp),z))
        if len(pp)<=best: continue
        reserved=set(endings(z))
        rest=Counter(s for p in pp for s in tails[p] if s not in reserved)
        if rest:
            n,s=max((n,s) for s,n in rest.items())
            free.append((n,len(pp),z,s))
            best=max(best,n)
    return groups,sorted(strict,reverse=True),sorted(free,reverse=True)

def best_partial(tails,groups,m):
    """If there is no 5/5 row, score <=4*m. Above that bound enumerate all candidates."""
    bytail=defaultdict(set)
    for p,suffixes in tails.items():
        for s in suffixes:
            bytail[s].add(p)
    best=(4*m, (), [])
    # A row short of one ending contributes at most four cells.
    bounds=[(4*m+sum(z[-1] in tails[p] for p in stems),z)
            for z,stems in groups.items()]
    for upper,z in sorted(bounds,reverse=True):
        if upper<=best[0]: break
        scores=Counter(p for s in forms(z) for p in bytail[s])
        top=sorted(((n,p) for p,n in scores.items()),reverse=True)[:m]
        best=max(best,(sum(n for n,_ in top),z,top))
    assert best[0]>4*m
    return best

def main():
    parts=[Counter(check.flat(check.rows(p))) for p in json.loads((LEX / check.P).read_text())]
    suf=(('e','y'),('e','d','y'),('ee','y'),('ee','d','y'),('y',))
    def prefixes(data,ss):
        return sorted({w[:-2] for w in data if len(w)>2 and w[-2:]==ss[0] and all(w[:-2]+s in data for s in ss)})
    ms=sum(parts,Counter())
    for d in [*parts,ms]:
        for cols in [suf[:-1],suf]:
            starters=prefixes(d,cols)
            print('size',sum(d.values()),'columns',len(cols),'rows',len(starters),'tokens',sum(d[p+s] for p in starters for s in cols))
    tsv('five.tsv','start ey edy eey eedy y total',[(check.name(p),*[ms[p+s] for s in suf],sum(ms[p+s] for s in suf)) for p in starters])
    m=len(starters)
    z=('b','cc','xy','fe')
    synth={f'word{n}':set(forms(z)) for n in range(m)}
    for i in range(3): synth[f'word{i}'].remove('bfe')
    g,st,fr=rankings(synth)
    assert best_partial(synth,g,m)[0]==5*m-3
    assert st[0][0]==m-3
    bank,_=load()
    latin=Counter(w for words in bank.values() for w in words)
    tails=split(latin)
    groups,strict,free=rankings(tails)
    print('Latin maxima, four / five / fifth independent',max(map(len,groups.values())),strict[0],free[0])
    rows=[]
    for label,record in [('linked',strict[0]),('independent',free[0])]:
        n,n4,z=record[:3]
        suf5=(*endings(z),z[-1] if label=='linked' else record[3])
        stems=sorted(p for p in groups[z] if suf5[-1] in tails[p])
        assert len(stems)==n
        print(label,suf5,stems)
        for p in stems:
            assert all(p+s in latin for s in suf5)
            rows.append([label,p,*[p+s for s in suf5]])
    tsv('five_latin.tsv','model start ey edy eey eedy y',rows)
    score,z,top=best_partial(tails,groups,m)
    assert score>4*m and len(top)==m
    print('max cells, unrestricted stems and fixed Y',score,'of',5*m,z,top)
    tsv('five_near.tsv','start matches ey edy eey eedy y',[(p,n,*[('' if p+s in latin else '*')+p+s for s in forms(z)]) for n,p in top])
if __name__=='__main__':main()
