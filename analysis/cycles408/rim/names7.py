"""Word equations on seven proposed readings. Exact search, not a likelihood."""
from sky import *
from core import flat,units,data,FILES
from collections import defaultdict
from itertools import permutations
import json,math
order='TJMSVmL'
proposals={'print':'TJVmSLM','mirror':'TJVmLSM','orbits':'MSVmLTJ'}
assert all(sorted(z)==sorted(order) for z in proposals.values())
forms={
 'label': 'saturnus iuppiter mars sol venus mercurius luna',
 'late': 'saturnus iuppiter mars sol venus mercuri9 luna',
 'genitive': 'saturni iovis martis solis veneris mercurii lune',
 'classical': 'saturni iovis martis solis veneris mercurii lunae',
 'one_p': 'saturnus iupiter mars sol venus mercurius luna',
}
zodiac='aries taurus gemini cancer leo virgo libra scorpio sagittarius capricornus aquarius pisces'.split()
def tableau(variant,uv):
    latin=forms[variant].split()
    if uv:latin=[s.replace('v','u') for s in latin]
    return dict(zip(order,latin))
def expand(t,key):return ''.join(key[v] for v in t)
def describe(key):
    return '-' if key is None else ' '.join(k+'='+(v or '_') for k,v in sorted(key.items()))
@lru_cache(maxsize=2048)
def allowed(s,n,lo):
    return frozenset(word for i in range(len(s)+1) for j in range(i+lo,min(len(s),i+len(s)//n)+1)
                     if not (word:=s[i:j]) or s.count(word)>=n)
def solve(eqs,lo=0):
    # For each input atom, admissible images must be disjoint occurrences
    # at least as numerous as this atom in every corresponding output.
    domains={}
    for x,y in eqs:
        for k,n in Counter(x).items():
            cand=allowed(y,n,lo)
            if k in domains:cand=cand&domains[k]
            if not cand:return None
            domains[k]=cand
    widths={k:max(map(len,s)) for k,s in domains.items()}
    key={k:next(iter(s)) for k,s in domains.items() if len(s)==1}
    def f(left):
        more=[];best=10**9;choice=None
        for x,y in left:
            while x and x[0] in key:
                val=key[x[0]]
                if not y.startswith(val):return False
                x=x[1:];y=y[len(val):]
            while x and x[-1] in key:
                val=key[x[-1]]
                if not y.endswith(val):return False
                x=x[:-1];y=y[:len(y)-len(val)]
            if not x:
                if y:return False
                continue
            small=large=0
            for ch in x:
                if ch in key:
                    small+=len(key[ch]);large+=len(key[ch])
                else:
                    small+=lo;large+=widths[ch]
            if len(y)<small or len(y)>large:return False
            more.append((x,y))
            for k,side in [(x[0],1),(x[-1],-1)]:
                n=x.count(k)
                a=max(lo,widths[k]-(large-len(y))//n)
                b=min(widths[k],lo+(len(y)-small)//n)
                if b<a:return False
                if b-a<best:
                    best=b-a;choice=k,side,a,b,y
        if not more:return True
        k,side,a,b,y=choice
        for j in range(a,b+1):
            w=y[:j] if side==1 else y[len(y)-j:]
            if w in domains[k]:
                key[k]=w
                if f(more):return True
                del key[k]
        return False
    ok=f(eqs)
    if ok:
        assert all(expand(x,key)==y for x,y in eqs) and min(map(len,key.values()),default=lo)>=lo
        return dict(key)
    return None
def maxset(eqs,lo):
    cons=tuple(eqs)
    # Monotonicity gives an exact search for largest feasible subsets.
    @lru_cache(None)
    def can(idx):return solve([cons[i] for i in idx],lo)
    out=[()];bad=[];n=len(cons)
    def grow(index,rem):
        if len(index)+len(rem)<len(out[0]):return
        if len(index)>len(out[0]):out[:]=[index]
        elif index and len(index)==len(out[0]):out.append(index)
        for i,j in enumerate(rem):
            if len(index)+len(rem)-i<len(out[0]):break
            new=index+(j,)
            if can(new) is not None:grow(new,rem[i+1:])
    grow((),tuple(range(n)))
    for k in range(1,n+1):
        for idx in combinations(range(n),k):
            if can(idx) is None:bad.append(idx)
        if bad:break
    return len(out[0]),len(out),out[0],can(out[0]),len(bad),bad[0] if bad else ()
def cmp(eva,latin,direction,decode):
    return [(a,b) if decode else (b,a) for a,b in zip([s[::direction] for s in eva],latin)]
def inscriptions():
    # Full labels, also a first-group-only sensitivity check.
    T=rows('candidate')
    for ed,end,mode,unit in product(('ZL','IT'),('am','ag'),('full','first'),(0,1)):
        if ed=='IT' and end=='ag' or end=='ag' and mode=='first':continue
        s=[z['variant'] for z in T if z['edition']==ed and (z['sector']!='5' or z['variant'].endswith(end))]
        assert len(s)==7 and '?' not in str(s)
        if mode=='first':s=[a.split('.')[0] for a in s]
        yield ed,end,mode,unit,[units(flat(a),unit) for a in s]
def test(nm):
    ok=0
    for ed,end,mode,unit,eva in inscriptions():
        for name,s in proposals.items():
            for variant,uv,d,decode,lo in product(forms,(0,1),(1,-1),(0,1),(1,0)):
                chart=tableau(variant,uv)
                lt=[chart[k] for k in s]
                eq=cmp(eva,lt,d,decode)
                key=solve(eq,lo)
                kj=key is not None
                record=[ed,end,mode,unit,name,variant,uv,d,decode,lo,int(kj),' '.join(eva),' '.join(lt),describe(key)]
                nm.append(record);ok+=int(kj)
    print(len(nm),'all seven',ok)
def sides():
    out=[]
    for ed in FILES:
        tx=data(ed)
        for row,start in [('outer',1),('inner',52)]:
            for chart,q in zip(('print','mirror'),reversed(rows('fit'))):
                lat=[zodiac[(int(q['offset'])-1+i*int(q['direction']))%12] for i in range(12)]
                for uv,unit,d,dec,lo in product((0,1),(0,1),(1,-1),(0,1),(1,0)):
                    lt=[s.replace('v','u') if uv else s for s in lat]
                    eva=[units(flat(tx['f67r2.'+str(i+start)][2]),unit) for i in range(12)]
                    sel=[i for i,w in enumerate(eva) if '?' not in w]
                    eq=[cmp(eva,lt,d,dec)[i] for i in sel]
                    key=solve(eq,lo)
                    out.append([ed,row,chart,uv,unit,d,dec,lo,len(eq),int(key is not None),
                                ' '.join(eva),' '.join(lt),describe(key)])
    table('sign_names','edition row chart v_as_u joined direction decode minimum n ok eva latin key',out)
    print('signs',len(out),sum(r[9] for r in out))
def limits():
    out=[];bad=[]
    for ed,end,mode,unit,eva in inscriptions():
        if end=='ag' or unit:continue
        for name,s in proposals.items():
            for variant,decode,lo in product(('label','genitive'),(0,1),(1,0)):
                chart=tableau(variant,0)
                lt=[chart[k] for k in s]
                eq=cmp(eva,lt,1,decode)
                n,m,idx,key,b,f=maxset(eq,lo)
                form=lambda indices:','.join(map(lambda i:s[i],indices))
                out.append([ed,mode,name,variant,decode,lo,n,m,form(idx),describe(key),len(f),b,form(f)])
                if variant=='label' and name=='print' and ed=='ZL' and mode=='full':
                    print(decode,lo,'largest',n,'first',form(idx),'conflict',form(f))
                    for k in range(1,8):
                        for inds in combinations(range(7),k):
                            e=[eq[i] for i in inds]
                            g=solve(e,lo)
                            bad.append([decode,lo,form(inds),len(inds),int(g is not None),
                                        ' '.join(a for a,b in e),' '.join(b for a,b in e),describe(g)])
    table('name_limits','edition mode chart variant decode minimum largest count examples key conflict_size conflicts conflict',out)
    table('incompatible','decode minimum names n ok input output key',bad)
def shuffled():
    out=[];stats=[]
    eva=next(s for ed,end,mode,unit,s in inscriptions() if ed=='ZL' and end=='am' and mode=='full' and unit==0)
    for variant,decode,lo in product(('label','genitive'),(0,1),(1,0)):
        chart=tableau(variant,0)
        count=0
        for p in permutations(order):
            lt=[chart[k] for k in p]
            eq=cmp(eva,lt,1,decode)
            key=solve(eq,lo)
            if key is not None:
                count+=1
                out.append([variant,decode,lo,''.join(p),describe(key)])
        print('permutations',variant,decode,lo,count,flush=True)
        stats.append([variant,decode,lo,count,math.factorial(len(order))])
    table('name_successes','variant decode minimum permutation key',out)
    table('name_shuffles','variant decode minimum valid n',stats)
def main():
    nm=[];test(nm)
    table('planet_names','edition end mode joined chart variant v_as_u direction decode minimum ok eva latin key',nm)
    sides();limits();shuffled()
if __name__=='__main__':main()

