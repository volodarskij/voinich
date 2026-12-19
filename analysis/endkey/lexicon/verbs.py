"""Find overlapping grids in inflectional paradigms, keeping one lemma per base."""
from lex import *
import sys
sys.path.insert(0,str(L.parent/'overlap'))
from resolve import patterns,NEED
from shared import ALT,SUF
from itertools import combinations
AA=('t','s','mus','tis','nt')
EE=('t','ret','at','bat','bit')
LINK=('t','ant','bant','at','bat')
def valid(a,v,words):
    pat=patterns(a,v)
    slots={name:defaultdict(set) for name in pat}
    for lemma,lex in words.items():
        for w in sorted(lex):
            if not w.endswith('t') or len(w)==1:continue
            u=w[:-1]
            for name,(hs,ss) in pat.items():
                if all(u+s in lex for s in ss):slots[name][u].add(lemma)
    return slots
def restrict(slots,a,v,bank):
    pat=patterns(a,v)
    return {name:{p:ls for p,ls in ps.items() if all(bank[p+s] for s in pat[name][1])} for name,ps in slots.items()}
def both(src,tgt):
    pairs=defaultdict(list)
    for p in sorted(tgt):
        for i in range(1,len(p)):
            if p[i:] in src:pairs[p[:i]].append((p[i:],p))
    return pairs
def report(pool):
    B,F,D,J,E,A=map(pool.get,'BFDJEA')
    p1,p2=both(B,B),both(D,J)
    choices=[]
    for q in sorted(p1.keys()&p2.keys()):
        for ok,qok in p1[q]:
            for ot,qot in p2[q]:
                if len({ok,qok,ot,qot})!=4:continue
                choices.append((q,ok,ot))
    short=[]
    for q,ok,ot in choices:
        for i in range(1,min(len(ok),len(ot))):
            if ok[:i]==ot[:i] and ok[i:] in J:
                short.append((q,ok[:i],ok[i:],ot[i:]))
    print('Q pairs',len(choices),'Q,O,K,T',len(short),short[:5])
    return choices,short
if __name__=='__main__':
    f,m,w=collect()
    for v in EE,LINK:
        data=valid(AA,v,w)
        for label,hold in [('paradigms',data),('positive',restrict(data,AA,v,f)),('medieval',restrict(data,AA,v,m))]:
            print(v,label,[(k,len(xs)) for k,xs in hold.items()])
            print('B',list(hold['B'])[:12])
            report(hold)
