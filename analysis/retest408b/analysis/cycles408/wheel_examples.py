"""Small independent exhaustive replay from ordinary spellings, including alternatives."""
from wheel import *
from itertools import product
def decode(s,reverse,shift,step):
    c=s[::-1] if reverse else s
    return ''.join('?' if v=='?' else ABC[(ABC.index(v)+shift+step*i)%23] for i,v in enumerate(c))
def exhaustive(s,pool):
    hits=[]
    for r,a,b in product([0,1],range(P),range(P)):
        x=decode(s,r,a,b)
        if x in pool:hits.append((r,a,b,x))
    return hits
def run():
    b=Bank()
    full={n:set(w) for n,w in b.words.items()}
    tab=[];answers=[];one=[];orig=cut('fachys','an')
    for w in ['fachys','otchol','otchdy','daldy','sholdy','daraiin','roloty','sory','ataiin','opchedy']:
        sk=cut(w,'an')
        for q in dict.fromkeys([sk]+([sk.replace('k','i')] if 'k' in sk else [])+
                                 [sk[:i]+'?'+sk[i+1:] for i,s in enumerate(sk) if s!='?']):
            sols=sorted(candidates(b,q))
            if '?' not in q:assert sorted((r,d,a,k) for r,a,d,k in exhaustive(q,full[len(q)]))==sols
            for r,d,a,k in sols:
                assert all(x=='?' or x==y for x,y in zip(decode(q,r,a,d),k,strict=True))
            tab.append((w,sk,q,len(sols),len({x[3] for x in sols}),' '.join(sorted(set(x[3] for x in sols))[:14])))
            answers.extend((w,sk,q,r,d,a,k) for r,d,a,k in sols)
    for r,a,d in product([0,1],range(P),range(P)):
        word=decode(orig,r,a,d)
        one.append([r,a,d,word,int(word in full[5])])
    write('wheel_fachys.tsv','reverse start step result hit',one)
    write('wheel_relaxed.tsv','word base skeleton count types examples',tab)
    write('wheel_candidates.tsv','word base skeleton reverse step start Latin',answers)
    assert sum(t[-1] for t in one)==0
if __name__=='__main__':run()
