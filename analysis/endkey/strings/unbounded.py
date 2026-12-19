"""Variable-length code for the original 11 signs, no dictionary length cutoffs."""
from bank import *
from itertools import combinations
from functools import lru_cache
import re
import gzip
SIGNS='q o k t e ee d y a r iin'.split()
HEAD='qok ok qot ot'.split()
TAIL='y ey eey edy eedy ar aiin'.split()
SIX='qokeedy qokedy oteedy qokar qotaiin qokey'.split()
MORE='okeey otedy qoky qoteedy qokeey qokeeody'.split()
def tokens(w):return re.findall('iin|ee|.',w)
def dec(w,k):return ''.join(k[t] for t in tokens(w))
def joins(v):
    pairs=defaultdict(set)
    for s in v:
        for i in range(1,len(s)-1):
            for j in range(i+1,len(s)):
                if s[j:] in v and s[:i]+s[j:] in v:
                    pairs[s[i:j],s[j:]].add(s[:i])
    return tuple((a,b,d,y) for (d,y),xs in sorted(pairs.items()) for a,b in combinations(sorted(xs),2))
# If E+D=B (or its mirror), two of the five words could coincide.
def by_pattern(table,minimum=4):
    groups=defaultdict(list)
    cache=lru_cache(1024)(joins)
    for (q,p),ts in sorted(table.items()):
        if len(ts)<minimum:continue
        for seq in cache(frozenset(ts)):groups[(q,p[0],*seq)].append(p)
    return groups
def ways(table,groups):
    for (q,h,e,b,d,y),raw in groups.items():
        for p,r in combinations(raw,2):
            for i in range(1,min(len(p),len(r))):
                if p[i-1]!=r[i-1]:break
                o=p[:i]
                yield q,o,p[i:],r[i:],e,b,d,y

def ar_i(tails,used=frozenset(),taken=frozenset()):
    choices=defaultdict(list)
    for s in sorted(tails-taken):
        for i in range(1,len(s)):
            if s[:i] in used or s[i:] in used or (used and s[:i]==s[i:]):continue
            choices[s[:i]].append(s[i:])
    for a,v in choices.items():
        for r,i in combinations(v,2):yield a,r,i

def main():
    c=banks()
    table=linked(c)
    groups=by_pattern(table)
    print('bases with required endings',len(groups),'groups, at least two starts',sum(len(v)>=2 for v in groups.values()),flush=True)
    total=Counter()
    def add(case,fields):
        nonlocal total
        total[case]+=1
        if case in out:return
        q,o,k,t,e,b,d,y=fields[:8]
        if len(fields)==11:
            args=dict(zip(SIGNS,fields))
            assert all(dec(p+s,args) in c for p in HEAD for s in TAIL)
            assert all(dec(w,args) in c for w in SIX+MORE[:-1])
            if 'inject' in case:assert len(set(args.values()))==11
        out[case]=fields
    out={};extensions=Counter();core=[];special=[]
    for q,o,k,t,e,b,d,y in ways(table,groups):
        codes=(q,o,k,t,e,b,d,y)
        used=set(codes)
        core.append(' '.join(codes))
        add('20_free',codes)
        inject=len(used)==8
        if inject:add('20_inject',codes)
        v=table[q,o+k]&table[q,o+t]
        # Distinct readings of the five endings, even before the A columns.
        old={y,e+y,b+y,e+d+y,b+d+y}
        assert old<=v
        # The two A endings can be chosen arbitrarily to relax the problem.
        if len(v)<7:continue
        add('28_anyAR_AI',codes)
        ext0=any(q+o+x+u+o+d+y in c for x in (k,t) for u in (e,b))
        ext1={e+o+d+y,b+o+d+y}<=v
        if ext0:add('28_anyAR_AI_qokeeody',codes)
        if ext1:add('28_anyAR_AI_both4',codes)
        if len(old)<5:continue
        ri=next(ar_i(v,taken=old),None)
        if ri:
            add('28_linked',(*codes,*ri))
            if ext1:add('28_linked_both4',(*codes,*ri))
        if not inject:continue
        ri=next(ar_i(v,used,old),None)
        if not ri:continue
        ans=(*codes,*ri)
        add('28_inject',ans)
        if ext0:
            # Put the correct B and K in position to generate qokeeody.
            for u,z in [(k,t),(t,k)]:
                for s,g in [(e,b),(b,e)]:
                    if q+o+u+g+o+d+y in c:
                        add('28_inject_qokeeody',(q,o,u,z,s,g,d,y,*ri))
                        special.append((q,o,u,z,s,g,d,y,*ri))
        if ext1:add('28_inject_both4',ans)
        extensions[(e,b,d,y)]+=1
    print('counts up to swaps of K,T or E,EE, except the QOK+EEODY witness',total)
    for k,v in out.items():print(k,*v)
    print('distinct ordered sets of endings with injective values',len(extensions),extensions.most_common(10))
    with gzip.GzipFile(filename=str(B/'cores.txt.gz'),mode='wb',mtime=0) as f:
        f.write(('\n'.join(core)+'\n').encode())
    write('survivors.tsv',' '.join(SIGNS),special)
    cases=sorted(set(out)|{'28_anyAR_AI_both4','28_linked_both4','28_inject_both4'})
    write('bounds.tsv','case count_or_witnesses '+' '.join(SIGNS),[[k,total[k],*out.get(k,()),*['']*(11-len(out.get(k,())))] for k in cases])
    observed=Counter(''.join(w) for w in original())
    assert all(observed[p+s]>0 for p in HEAD for s in TAIL+['eody','eeody'])
    cells=[]
    for case,fields in out.items():
        if len(fields)!=11:continue
        args=dict(zip(SIGNS,fields))
        for p in HEAD:
            for suf in TAIL+['eody','eeody','eed','eeo']:
                w=p+suf
                s=dec(w,args)
                cells.append([case,w,observed[w],s,c.get(s,0)])
    write('examples.tsv','case word open56 latin bank_mask',cells)
if __name__=='__main__':main()
