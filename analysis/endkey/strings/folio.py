"""Independent, short-word first solver for the local f66r challenge."""
from bank import *
from unbounded import dec
from itertools import product
from bisect import bisect_left
from functools import lru_cache
SIG='q o k e ee d y'.split()
ORDER='qokeeody qokeody qokeey qokeedy okedy ykeeody dyky keody'.split()
LOCAL='kedy okeody qoky oky qokedy qokey kody dy'.split()

def enum_keys(c,reverse=False,empty=frozenset()):
    # Generate only from dyky, ykeeody, qokeey, qokeedy and okedy.
    # Neither long anchor is used to find the values of any sign.
    assert len(empty)<=1
    def pos(t):return int(t not in empty)
    def splits(s,first,second):
        if first in empty:
            if s:yield '',s
        elif second in empty:
            if s:yield s,''
        else:
            for i in range(1,len(s)):yield s[:i],s[i:]
    db=set(w[::-1] for w in c) if reverse else set(c)
    rev=sorted(w[::-1] for w in db)
    @lru_cache(maxsize=16384)
    def qopts(s):
        if 'q' in empty:return {''} if s in db else set()
        r=s[::-1]
        a=bisect_left(rev,r)
        out=set()
        for j in range(a,len(rev)):
            w=rev[j]
            if not w.startswith(r):break
            if len(w)>len(r):out.add(w[len(r):][::-1])
        return out
    # If dyky=D Y K Y, ykeeody must start in Y K and end in D Y.
    wants=defaultdict(list)
    for w in db:
        n=len(w)
        ys=[0] if 'y' in empty else range(1,(n-pos('d')-pos('k'))//2+1)
        for m in ys:
            y=w[n-m:]
            body=w[:n-m]
            if 'd' in empty:js=[0]
            elif 'k' in empty:js=[len(body)-m]
            else:js=range(1,len(body)-m)
            for j in js:
                if body[j:j+m]!=y:continue
                d=body[:j];k=body[j+m:]
                if int(bool(d))!=pos('d') or int(bool(k))!=pos('k'):continue
                wants[y+k,d+y].append((d,k,y))
    def fill(needs,minimum):
        ls=defaultdict(set)
        for p,r in needs:ls[p].add(r)
        ans=defaultdict(list)
        mi=min(map(len,ls),default=10000)
        for w in db:
            for i in range(mi,len(w)-minimum):
                v=w[:i]
                if v not in ls:continue
                for j in range(i+minimum,len(w)):
                    if w[j:] in ls[v]:ans[v,w[j:]].append(w[i:j])
        return ans
    mids=fill(wants,pos('ee')+pos('o'))
    core=[]
    for pr,bs in mids.items():
        for d,k,y in wants[pr]:
            for box in bs:
                for b,o in splits(box,'ee','o'):
                    stem=o+k+b
                    x=qopts(stem+d+y)
                    if not x:continue
                    for q in x:
                        if q+stem+y in db:core.append((q,o,k,b,d,y))
    rests=fill({(o+k,d+y) for q,o,k,b,d,y in core},pos('e'))
    for q,o,k,b,d,y in core:
        for e in rests.get((o+k,d+y),()):
            if int(bool(e))==pos('e'):
                yield (q,o,k,e,b,d,y)

def verify(c,empty=frozenset(),reverse=False):
    found=sorted(enum_keys(c,reverse,empty))
    assert len(found)==len(set(found))
    table=[]
    for v in found:
        assert {k for k,t in zip(SIG,v) if not t}==empty
        key=dict(zip(SIG,v))
        w=[dec(t,key) for t in ORDER+LOCAL]
        if reverse:w=[x[::-1] for x in w]
        assert all(t in c for t in w[2:7])
        table.append((v,w))
    return table
def main():
    c=banks()
    out=[];tests=[];candidate=[];freq=[];held=[]
    for reverse,erased in [(False,'-'),(True,'-')]:
        empty=set() if erased=='-' else {erased}
        tab=verify(c,empty,reverse)
        print('reverse',int(reverse),'erased',erased,'base',len(tab),flush=True)
        for mode in ('any','e_diff','distinct_signs','distinct_words'):
            def accept(v,w):
                if mode=='e_diff':return v[3]!=v[4]
                if mode=='distinct_signs':return len(set(v))==7
                if mode=='distinct_words':return len(set(w[:8]))==8
                return True
            records=[(v,w) for v,w in tab if accept(v,w)]
            t=[]
            for j in (0,1,2,3):
                selected=[(v,w) for v,w in records if all(w[i] in c for i in (0,1) if j>>i&1)]
                n8=sum(w[7] in c for _,w in selected)
                t.extend([len(selected),n8])
                if selected and j==3:
                    v,w=max(selected,key=lambda p:(p[1][7] in c,len(set(p[1][:8]))))
                    candidate.append([int(reverse),erased,mode,*[x or '-' for x in v],*w[:8],int(w[7] in c)])
            if mode=='any':print('base, +qokeeody, +qokeody, +both, paired with keody:',t,flush=True)
            out.append([int(reverse),erased,mode,*t])
        if not reverse:
            from drop_one import other_checks
            other_checks(tab,c)
        for v,w in tab:
            if all(x in c for x in w[:7]):
                held.extend([[int(reverse),word,reading,c.get(reading,0)] for word,reading in zip(ORDER+LOCAL,w)])
        if reverse or empty:continue
        for v,w in tab:
            if all(x in c for x in w[:7]):
                tests.append((v,w))
        assert len(tests)==1
        key,decoded=tests[0]
        assert not any(w in c for w in decoded[7:9])
        f,m,_=collect()
        for t,x in zip(ORDER+LOCAL,decoded):
            freq.append([t,x,c.get(x,0),f.get(x,'-'),m.get(x,'-')])
        print('sole key',key,'predictions',list(zip(ORDER+LOCAL,decoded)))
    write('local_solver.tsv','reverse erased restriction base5 base5_keody add_long add_long_keody add_short add_short_keody both7 both8',out)
    write('local_examples.tsv','reverse erased restriction '+' '.join(SIG+ORDER)+' eighth_in_bank',candidate)
    write('local_held.tsv','reverse word reading bank_mask',held)
    write('local_prediction.tsv','word reading bank_mask all_frequency medieval_frequency',freq)
if __name__=='__main__':main()
