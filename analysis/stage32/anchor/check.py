#!/usr/bin/env python3
"""Offline, deterministic. Run python3 check.py. Optional --verify to refetch GC/FG."""
from collections import Counter, defaultdict
from pathlib import Path
from itertools import product, combinations, permutations
from hashlib import sha256
from math import comb, perm
from fractions import Fraction
import re, json, sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE.parent))
import iv

def extra(name):
    """Extracts of public GC2a (v101) and FG2a. Optional online integrity test."""
    b=(HERE/(name.lower()+'_extract.txt')).read_bytes()
    if '--verify' in sys.argv:
        from urllib.request import urlopen,Request
        url='https://www.voynich.nu/data/'+name+'2a-n.txt'
        with urlopen(Request(url, headers={'User-Agent':'curl/8.11.1'}), timeout=30) as resp:
            lines=resp.read().splitlines(keepends=True)
        match=rb'^<f(49v|57v|66r)[.>]([^>]+(L0|Cc)>)'
        assert b == b''.join(s for s in lines if re.match(match,s))
    return {s.split(',')[0][1:]:s.split('>',1)[1].strip()
            for s in b.decode().splitlines()}

def column(rows,p):
    return [r.raw for r in rows if r.kind=='L0' and r.p==p
            and (p!='f66r' or 16<=r.line<=49)]

def cells(r):
    # Preserve doubtful and multi-letter cells as barriers in sequence tests.
    return re.split(r'[.,]|<->|<~>',r.raw)

def ccs(rows):
    return {r.name:cells(r) for r in rows if r.kind=='Cc'}

def triple(seq):
    # Longest exact factor with three disjoint occurrences. Unknown cells never match.
    for width in range(len(seq)//3,0,-1):
        found=defaultdict(list)
        for i in range(len(seq)-width+1):
            t=tuple(seq[i:i+width])
            if not any('?' in v or '[' in v for v in t): found[t].append(i)
        wins=[(t,[x+1 for x in ijk]) for t,L in found.items()
               for ijk in combinations(L,3)
               if min(ijk[1]-ijk[0],ijk[2]-ijk[1])>=width]
        if wins: return dict(width=width,solutions=len(wins),examples=wins[:8])
    return dict(width=0,solutions=0,examples=[])

def merge(seq,*classes):
    table={x:group[0] for group in classes for x in group}
    return [table.get(x,x) for x in seq]

def markov_bound(seq):
    # Union over every position triple and every ordered six-symbol word.
    n=len(seq)
    counts=Counter(seq)
    eligible=[x for x in counts if counts[x]>=3]
    assert max(counts.values())<6 and len(eligible)==6
    num=comb(n-3*6+3,3)*perm(len(eligible),6)
    for symbol in eligible: num*=perm(counts[symbol],3)
    result=Fraction(num,perm(n,18))
    return dict(n_pos_triples=comb(n-3*6+3,3),max_expected=str(result),
                upper_p=float(result),counts=counts)

def projection(seq):
    # Keep one r at a time, anchoring f/p and allowing both directions.
    cycle=[s for s in merge(seq,'fp') if s in {'f','r','o','y'}]
    start=cycle.index('f')
    cycle=cycle[start:]+cycle[:start]
    opts={''.join(c for k,c in enumerate(cycle) if c!='r' or k==i)
          for i,x in enumerate(cycle) if x=='r'}
    return dict(projected=''.join(cycle),single_r=sorted(opts),
                matches=sorted(opts & {'fory','fyro'}))

def alternation(rows):
    tests={'literal':[],**{''.join(p):[p] for p in combinations('fpkt',2)}}
    S={p:column(rows,p) for p in ['f66r','f75v','f76r']}
    S.update({name:a for name,a in ccs(rows).items() if not name.startswith('f57v.')})
    # Deliberately exclude f49v AND all of f57v; count maximal matching factors
    # among all positions, including within streams but excluding self-overlap.
    # A Cc locus closes on itself. Multi-character cells and '?' are barriers.
    singles=re.compile(r'(?:[a-zA-Z]|sh|ch|@\d+;v?)$')
    def lengths(classes):
        windows=defaultdict(list)
        best=[0,0]
        for name,seq in S.items():
            seq=merge(seq,*classes)
            n=len(seq)
            loop=name.startswith('f') and '.' in name
            if loop: seq=seq*2
            for i in range(n):
                unit=[]
                for j in range(i,min(i+n,len(seq))):
                    if not singles.fullmatch(seq[j]): break
                    unit.append(seq[j])
                    key=tuple(unit)
                    for other,k in windows[key]:
                        if other==name and (i-k<len(unit) or (loop and n-(i-k)<len(unit))):
                            continue
                        category=int(other!=name)
                        best[category]=max(best[category],len(unit))
                    windows[key].append((name,i))
        return dict(within=best[0],between=best[1])
    return {'streams':len(S),'talls':{p:dict(Counter(c for c in seq if c in list('fpkt')))
                                      for p,seq in S.items() if set(seq)&set('fpkt')},
            'max':{k:lengths(v) for k,v in tests.items()}}

def textcheck(rows,steps):
    # Three blocks of six physical rows. Fixed first, rotate other two.
    text=[r for r in rows if r.p=='f49v' and r.kind=='P0']
    assert len(text)==26
    starts=[0,8,15]
    def features(row):
        s=row.raw.replace('<%>','').replace('<$>','')
        s=re.sub(r'\[[^]]+\]','?',s)
        first=s[0] if s[0].isalpha() else None
        last=s[-1] if s[-1].isalpha() else None
        return first,last,frozenset(filter(None,row.words))
    blocks=[[features(text[start+i]) for i in steps] for start in starts]
    width=len(steps)
    def score(lag):
        a,b,c=0,0,0
        for i in range(width):
            for x,y in combinations([block[(i+j)%width] for block,j in zip(blocks,lag)],2):
                a+=x[0]!=None and x[0]==y[0]
                b+=x[1]!=None and x[1]==y[1]
                c+=len(x[2]&y[2])
        return (a,b,c)
    ref=[score((0,i,j)) for i,j in product(range(width),repeat=2)]
    def test(d):
        return {'observed':d[0],'mean':sum(d)/len(d),'ge':sum(x>=d[0] for x in d),
                'total':len(d),'max':max(d)}
    return {name:test(d) for name,d in zip(['first','last','common_words'],zip(*ref))}

def tall_test(seq):
    # Fix positions of all tall glyphs AND the five following cells.
    idx=[i for i,x in enumerate(seq) if x in list('fpkt')]
    pairs=[tuple(p) for p in combinations('fpkt',2)]
    assert idx==[0,6,8,15,24]
    assignments=set(permutations(seq[i] for i in idx))
    def heads(a): return {a[i] for i in [0,2,3]}
    return dict(positions=[i+1 for i in idx],total=len(assignments),
                FP=sum(heads(a)<=set('fp') for a in assignments),
                any_pair=sum(any(heads(a)<=set(p) for p in pairs) for a in assignments))

def diagnostics():
    rows={k:iv.read(k) for k in ('ZL','IT')}
    gc,fg=extra('GC'),extra('FG')
    q={**{k:{r.name:r.raw for r in data} for k,data in rows.items()},'GC':gc,'FG':fg}
    seqs={k:[a['f49v.'+str(i)] for i in range(1,52,2)] for k,a in q.items()}
    z=seqs['ZL']
    zring=ccs(rows['ZL'])['f57v.3']
    iring=ccs(rows['IT'])['f57v.3']
    # v101 'oe' in the last sector lacks a dot, but its letters are two signs.
    gring=re.findall(r'@\d+;|[^.]',gc['f57v.3'])
    assert (len(zring),len(iring),len(gring))==(68,69,68)
    windows=[zring[i:i+17] for i in range(0,68,17)]
    canon=merge(z,'fp',('r','@192;'))
    where={'ZL':zring,'GC':gring,'IT':iring}
    def summaries(s):
        return {str(i+1):part for i,part in enumerate(zip(*(s[j:j+17]
                for j in range(0,68,17)))) if len(set(part))>1}
    answers={
      'sha256':{k:sha256(p.read_bytes()).hexdigest() for k,p in iv.FILES.items()},
      'f49v':{k:{'runs':[s[i:i+6] for i in [0,8,15]],'tail':s[21:],
                  'initial_of_runs':[s[i] for i in [0,8,15]],'raw_triple':triple(s)}
              for k,s in seqs.items()},
      'f49v_zl_tests':{
        'f_p_only':triple(merge(z,'fp')),'r_192_only':triple(merge(z,('r','@192;'))),
        'both':triple(canon),'all_pairs_after_r_192':{''.join(p):
              triple(merge(z,p,('r','@192;')))['width'] for p in combinations('fpkt',2)},
        'bound':markov_bound(canon),'cond':tall_test(z)},
      'f49v_gc_y164':triple(merge(seqs['GC'],('y','@164;'))),
      'f57v3':{k:{'cells':len(s),'slot_9':s[8:68:17],
                   'variable_slots_first68':summaries(s),'extra':s[68:]} for k,s in where.items()},
      'order_check_ZL':[projection(w) for w in windows],
      'shared_rare_ZL':sorted({x for x in z if x.startswith('@')}&set(zring)),
      'f66r':{k:{'23_to_25':[a['f66r.'+str(i)] for i in range(23,26)],
                '36_to_43':[a['f66r.'+str(i)] for i in range(36,44)]}
               for k,a in q.items()},
      'additional_lists':{k:alternation(v) for k,v in rows.items()},
      'right_text':{k:{'six':textcheck(v,range(6)),'five':textcheck(v,range(1,6))}
                    for k,v in rows.items()}}
    return answers

if __name__=='__main__':
    print(json.dumps(diagnostics(),indent=2,ensure_ascii=False))
