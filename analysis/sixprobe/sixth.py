"""Find how often A+O+D+Y can accompany the four endings and independent fifth."""
from five import check, LEX, json, defaultdict, Counter, load, endings, tsv, split, full_rows

def candidates(tails,m,distinct=False):
    for (a,b,d,y),stem in full_rows(tails).items():
        if len(stem)<m:continue
        fifth=defaultdict(set)
        for p in stem:
            for s in tails[p]-set(endings((a,b,d,y))):
                fifth[s].add(p)
        for s,pp in sorted(fifth.items()):
            if len(pp)<m:continue
            for A,B in ((a,b),(b,a)):
                z=(A,B,d,y)
                ins=defaultdict(list)
                for p in sorted(pp):
                    for suffix in tails[p]:
                        if distinct and suffix in (*endings(z),s): continue
                        if len(suffix)>len(A+d+y) and suffix.startswith(A) and suffix.endswith(d+y):
                            ins[suffix[len(A):-len(d+y)]].append(p)
                n,o=(max((len(v),o) for o,v in ins.items()) if ins else (0,''))
                yield min(n,m),z,s,len(pp),o,tuple(ins[o]),tuple(sorted(pp))

def main():
    ms=Counter(w for p in json.loads((LEX / check.P).read_text()) for w in check.flat(check.rows(p)))
    ss=(('e','y'),('e','d','y'),('ee','y'),('ee','d','y'),('y',))
    ps=sorted({w[:-2] for w in ms if len(w)>2 and w[-2:]==ss[0] and all(w[:-2]+s in ms for s in ss)})
    m=len(ps)
    allsix=[(check.name(p),ms[p+('e','o','d','y')]) for p in ps]
    print('open56 eody',sum(n>0 for p,n in allsix),'of',m,allsix)
    tsv('eody.tsv','start eody',allsix)
    z=('u','x','abc','d')
    fake={str(j):set(endings(z))|{'free'}|({'ulabcd'} if j%2==0 else set()) for j in range(m)}
    assert max(x[0] for x in candidates(fake,m))==(m+1)//2
    bank,_=load()
    latin=Counter(w for words in bank.values() for w in words)
    data=sorted(candidates(split(latin),m),reverse=True)
    tsv('insert.tsv','hits A B D Y fifth available O match_starts eligible_starts',
        [(n,*z,s,r,o,','.join(matched),','.join(st)) for n,z,s,r,o,matched,st in data])
    print('Latin',len(data),'choices incl A/B order. Max with eody',data[0])
    print('Counts',sorted(Counter(x[0] for x in data).items()))
    distinct=sorted(candidates(split(latin),m,True),reverse=True)
    tsv('distinct.tsv','hits A B D Y fifth available O match_starts eligible_starts',
        [(n,*z,s,r,o,','.join(matched),','.join(st)) for n,z,s,r,o,matched,st in distinct])
    print('Distinct sixth best',distinct[0])
    viable=[(z,o) for n,z,s,r,o,*_ in data if n>=sum(f>0 for _,f in allsix)]
    print('Full transfers',len(viable),'observed best assignments',sorted(set(viable)))
if __name__=='__main__':main()
