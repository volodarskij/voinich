"""Two incompatible readings of identical observations with fully invertible codes.
The names here are arbitrary assignments, never claims of translation.
"""
from corpus import *
ABC='abcdefghilmnopqrstuvxyz'
titles=['pisces aries taurus gemini cancer leo virgo libra scorpio sagittarius',
        'martius aprilis maius iunius iulius augustus september october november december']
def minimal():
    rows=read('unique_cuts.tsv')
    cuts={r['code']:(r['left'],r['right']) for r in rows if r['set']=='agree' and r['units']=='glyphs' and r['model']=='free'}
    assert cuts and all(w==a+b and a and b for w,(a,b) in cuts.items())
    L,R=[sorted({row[d] for row in cuts.values()}) for d in (0,1)]
    assert len(L)==len(R)==69
    assert len({eva(x+y) for x in L for y in R})==4761
    assert all(glyphs(eva(x+y))==x+y for x in L for y in R)
    return {eva(w):(eva(x),eva(y)) for w,(x,y) in cuts.items()}
def select(cuts,pool):
    # First non-reusing left/right cells on the first diagram of every sign.
    # No name enters this choice.
    keys=[p.split()[0] for p in core.PAGES]
    used=[set(),set()]
    marked={}
    for p in keys:
        for a,w in pool.items():
            if pg(a)==p and not any(x in s for s,x in zip(used,cuts[w])):
                marked[p]=a
                for s,x in zip(used,cuts[w]):s.add(x)
                break
    assert len(marked)==len(keys)
    return marked
def assign(stems,rules):
    count=Counter(rules.values())
    if max(count.values(),default=0)>3:return None
    d={};at=Counter()
    for x,c in sorted(rules.items()):at[c]+=1;d[x]=(c,at[c])
    remaining=sorted(set(stems)-set(rules))
    free=[(c,t) for t in (1,2,3) for c in ABC if t>at[c]]
    d.update(dict(zip(remaining,free,strict=True)))
    return d
def make(cuts,chosen,pool,words):
    sides=[]
    for j in (0,1):
        rules={}
        for p,a in chosen.items():
            w=pool[a];piece=cuts[w][j]
            c=words[SIG[p]][j]
            if piece in rules and rules[piece]!=c:return
            rules[piece]=c
        d=assign({t[j] for t in cuts.values()},rules)
        if not d:return
        sides.append(d)
    return sides
def allpanels(cuts,pool,sources):
    # After seeing the free dictionary we allow selection on all 12 panels.
    # Try earlier unbroken groups first. Require the exact same 12 labels
    # to be assigned under the two tables at once. This is intentionally fitted.
    pages=sorted(SIG,key=lambda p:([2,4,9,1,7,5,0,3,8,6].index(SIG[p]),p))
    words=[t.split() for t in titles]
    def pick(j,chosen,rules):
        if j==len(pages):return chosen
        p=pages[j]
        for a in sorted([a for a in pool if pg(a)==p],key=lambda a:(a not in sources,int(a.split('.')[1]))):
            positions=cuts[pool[a]]
            cc=[t.copy() for t in rules]
            good=True
            for n,vals in enumerate(cc):
                x=positions[n%2];c=words[n//2][SIG[p]][n%2]
                if x in vals and vals[x]!=c:good=False;break
                vals[x]=c
                if list(vals.values()).count(c)>3:good=False;break
            if good:
                ans=pick(j+1,chosen|{p:a},cc)
                if ans:return ans
    return pick(0,{},[{} for i in range(4)])
def main():
    variants=groups();pool=variants['agree'];cuts=minimal()
    raw=select(cuts,variants['one'])
    full=allpanels(cuts,pool,variants['one'])
    assert full
    cellsout=[];answers=[];placed=[]
    for group,choice in [('ten',raw),('twelve',full)]:
        for p,a in sorted(choice.items(),key=lambda z:list(SIG).index(z[0])):
            w=pool[a]
            placed.append([group,p,a,int(a in variants['one']),w,*cuts[w],*[t.split()[SIG[p]][:2] for t in titles]])
        for label,s in zip(('signs','months'),titles):
            names=s.split();sides=make(cuts,choice,pool,names);assert sides
            for j,side in enumerate(sides):
                cellsout.extend([group,label,j,y,L,x] for x,(L,y) in sorted(side.items(),key=lambda z:z[1][::-1]))
            lookup={x+y:(a+b,i,k) for x,(a,i) in sides[0].items() for y,(b,k) in sides[1].items()}
            encode={(u,i,k):w for w,(u,i,k) in lookup.items()}
            assert len(encode)==len(lookup)==69*69
            for a,w in pool.items():
                code,i,k=lookup[w];assert encode[code,i,k]==w
                p=pg(a);target=names[SIG[p]][:2];hit=int(code==target);sel=int(a==choice.get(p))
                assert not sel or hit
                answers.append((group,label,p,a,w,code,i,k,target,hit,sel))
    table('assignments.tsv','demo panel address one EVA prefix suffix signs months',placed)
    table('codes.tsv','demo key position deck letter output',cellsout)
    table('readings.tsv','demo key panel address EVA pair deck1 deck2 desired match assigned',answers)
    for demo in ('ten','twelve'):
        for label in ('signs','months'):
            print(demo,label,[(r[3],r[5]) for r in answers if r[0]==demo and r[1]==label and r[-2] and not r[-1]])
if __name__=='__main__':main()
