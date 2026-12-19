"""Exploratory follow-up. No imports from experiment.py, no writes beyond this folder."""
import sys, csv, re
from collections import Counter, defaultdict
from functools import lru_cache
from math import comb
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage30'))
import iv

def save(name, rows):
    with (D/name).open('w',newline='') as f:
        writer=csv.DictWriter(f, fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def variant(w):
    m=re.search('[cs]h',w)
    return (w[:m.start()]+'_'+w[m.end():],int(m[0]=='sh')) if m else ('',0)

def forced(a,b):
    # Intersect matches across ALL longest common subsequences of legible tokens.
    @lru_cache(None)
    def f(i,j):
        if i==len(a) or j==len(b):
            return 0,frozenset()
        options=[f(i+1,j),f(i,j+1)]
        if a[i] and a[i]==b[j]:
            n,common=f(i+1,j+1)
            options.append((n+1,common|{(i,j)}))
        best=max(n for n,v in options)
        return best,frozenset.intersection(*(v for n,v in options if n==best))
    result=f(0,0)[1]
    f.cache_clear()
    return dict(result)

def unique_triples(words):
    c=Counter(zip(words,words[1:],words[2:]))
    return {t for t,n in c.items() if n==1}

def collect():
    books=[]
    for book in ('ZL','IT'):
        rows=[r for r in iv.read(book) if r.kind.startswith('P')]
        byname={r.name:r for r in rows}
        assert len(rows)==len(byname)
        books.append(byname)
    zl,it=books
    print('P rows ZL/IT/common',len(zl),len(it),len(zl.keys() & it.keys()))
    for name,r in zl.items():
        if name not in it:
            continue
        t=it[name]
        if (r.q,r.p)!=(t.q,t.p):
            continue
        a,b=r.words,t.words
        un=unique_triples(a)&unique_triples(b)
        if not un:
            continue
        mapping=forced(a,b)
        for j in range(1,len(a)-1):
            z=tuple(a[j-1:j+2])
            if not all(z) or z not in un:
                continue
            k=mapping.get(j,-1)
            if not 0<k<len(b)-1 or mapping.get(j-1)!=k-1 or mapping.get(j+1)!=k+1:
                continue
            assert tuple(b[k-1:k+2])==z
            if r.cuts[j-1:j+1]!=['.','.'] or t.cuts[k-1:k+1]!=['.','.']:
                continue
            left,word,right=z
            key,sh=variant(word)
            if not key or variant(right)[0] or variant(left)[0]==key:
                continue
            yield dict(q=r.q,page=r.p,row=name,zpos=j+1,ipos=k+1,zn=len(a),inn=len(b),
                       same=int(j==k and len(a)==len(b)),left=left,word=word,right=right,
                       key=key,sh=sh,next_q=int(right.startswith('q')),
                       single_initial=int(key.startswith('_') and not re.search('[cs]h',key)),
                       third=3*j//len(a),rightthird=3*(j+1)//len(a),length=len(right),
                       tail=right.removeprefix('q'),taillen=len(right.removeprefix('q')))

def analyze(data,align,center,where,match):
    groups=defaultdict(list)
    for r in data:
        if align=='equal' and not r['same']:continue
        if where=='noMT' and r['q'] in ('M','T'):continue
        if center=='initial' and not r['single_initial']:continue
        criteria=() if match=='base' else tuple(r[k] for k in match.split('+'))
        groups[r['page'],r['key'],criteria].append(r)
    dist=np.array([1.])
    weight=score=0.
    cells=informative=total=win=loss=tie=hits=0
    pages=set()
    byq=defaultdict(float)
    for g in groups.values():
        n=len(g)
        h=sum(r['sh'] for r in g)
        if h==0 or h==n:continue
        m=sum(r['next_q'] for r in g)
        a=sum(r['sh']*r['next_q'] for r in g)
        cells+=1
        total+=n
        pages.add(g[0]['page'])
        w=a*(n-h-m+a)
        l=(h-a)*(m-a)
        t=h*(n-h)-w-l
        assert abs((w-l)/n-(a-h*m/n))<1e-10
        win+=w;loss+=l;tie+=t
        weight+=h*(n-h)/n
        score+=(w+t/2)/n
        if 0<m<n:
            byq[g[0]['q']]+=a-h*m/n
            informative+=1
            hits+=a
            pmf=np.array([comb(m,i)*comb(n-m,h-i)/comb(n,h) for i in range(min(m,h)+1)])
            assert abs(sum(pmf)-1)<1e-12
            dist=np.convolve(dist,pmf)
    observed=score/weight if weight else 0
    assert abs(score-weight/2-sum(byq.values())/2)<1e-8
    return dict(align=align,center=center,scope=where,match=match,cells=cells,
                variable=informative,n=total,pages=len(pages),win=win,loss=loss,tie=tie,
                weighted=round(observed,6) if weight else '-',
                raw=round((win+tie/2)/(win+loss+tie),6) if weight else '-',
                p=f'{sum(dist[hits:]):.6g}' if weight else '-',
                plus=sum(v>1e-9 for v in byq.values()),minus=sum(v< -1e-9 for v in byq.values()))

if __name__=='__main__':
    assert forced(['a','b','a'],['b','a'])=={1:0,2:1}
    assert forced(['a','a'],['a'])=={}
    data=list(collect())
    print('agreed eligible',len(data),'different lengths',sum(r['zn']!=r['inn'] for r in data))
    save('agreed.tsv',data)
    records=[analyze(data,a,c,w,m) for a in ('forced','equal')
             for c in ('first','initial') for w in ('all','noMT')
             for m in ('base','third','length','third+length','zpos+length','rightthird+length','taillen','third+taillen','tail')]
    save('results.tsv',records)
