"""Independent checks for report counters, model records and reversible recoding."""
from reader import *
from source import load
from transform import change
from four import make, index, perms, scores
from power import attack
def main():
    rr=rows()
    v=[t for t in rr if t.q=='T']
    # Count by direct regex, no label().
    Q=Counter();D=Counter()
    for r in v:
        t='.'.join(r.words)
        for i in range(len(r.words)-1):
            if any(r.cuts[j]!='.' for j in range(max(0,i-1),min(len(r.cuts),i+2))):continue
            x,y=r.words[i:i+2]
            if x and re.fullmatch('q?o[kt].*',y):Q[x.endswith('y'),y.startswith('q')]+=1
            if x and re.fullmatch('d?a.+',y):D[x[-1] not in 'rs',y.startswith('d')]+=1
    assert [Q[b] for b in itertools.product(range(2),repeat=2)]==[743,337,518,967]
    assert [D[b] for b in itertools.product(range(2),repeat=2)]==[315,10,225,179]
    for view in ('ZL','IT'):
        for r in read(view):
            w=change(r.words,r.cuts)
            assert change(w,r.cuts)==r.words
    a=load(B/'forecast.tsv')
    u=[d for d in a if d['view']=='ZL' and d['level']=='3' and d['local']=='1']
    scores1={t['where']:t for t in u}
    assert len(scores1)==len(u)==Q.total()+D.total()
    for f,m in [('Q',1851),('D',614)]:
        assert sum((float(t['prob'])>=.5)==int(t['bit']) for t in u if t['family']==f)==m
    for where in ('f108r.45.11','f108r.46.11','f103r.13.4','f103r.15.2'):
        t=scores1[where];p,line,i=where.split('.')
        assert abs(answer(t['left'],t['stem'],p,'ZL',int(line),int(i))[2]-float(t['prob']))<1e-6
    v=next(data('ZL'))[2]
    for mode in ('one','row','more','loose'):
        pairs=make(v,mode)
        assert len({(t.p,t.line,i) for a,b in pairs for t in (a,b) for i in (t.i,t.i+1)})==len(pairs)*4
        if mode=='row':assert len({(t.p,t.line) for a,b in pairs for t in (a,b)})==len(pairs)*2
        for a,b in pairs:assert a.stem[2:]==b.stem[2:] and a.p==b.p and a.line!=b.line and a.pred==0 and b.pred==1
        exact={r['perm']:r for r in load(B/'exact.tsv') if r['mode']==mode}
        # Verify the exact tail with direct pair discordances and combinatorial probabilities.
        for perm in perms:
            tail=1.
            for grp in [pairs,*groupby(pairs,lambda t:t[0].sheet).values()]:
                cells=Counter((index(a),perm[index(b)]) for a,b in grp)
                for k in range(4):
                    left=sum(n for (i,j),n in cells.items() if i==k and j!=k)
                    right=sum(n for (i,j),n in cells.items() if i!=k and j==k)
                    n=left+right
                    tail=min(tail,56*sum(math.comb(n,i) for i in range(min(left,right)+1))/2**n)
            assert abs(float(exact[''.join(map(str,perm))]['bound'])-tail)<1e-12
    print('OK — raw counts, all loci round-trip, 3294 forecasts, four historical examples and 96 exact bounds')
if __name__=='__main__':main()
