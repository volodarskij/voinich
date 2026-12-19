"""Exploratory tests on physically grouped leaves. Requires Python 3.10+."""
from collections import defaultdict, Counter
from itertools import combinations, product
from pathlib import Path
from statistics import mean
from functools import lru_cache
import csv
import math
import re

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
META = {s.split('>')[0][1:]: dict(re.findall(r'\$([A-Z])=([^ >]+)', s))
        for s in (ROOT / 'data/ZL3b-n.txt').read_text().splitlines() if re.match(r'^<f[^., ]+>', s)}
with (BASE.parent / 'stage61/out/manuscript.tsv').open() as source:
    LINES = list(csv.DictReader(source, delimiter='\t'))
ED = ['ZL', 'IT', 'ZL_join']
MASKS = {'ch/sh': ('ch|sh','ch','sh'), 'k/t': ('[kt]','k','t'),
         'e/ee': ('e+','e','ee'), 'in/iin': ('i+(?=n$)','i','ii')}
LETTERS = re.compile(r'[oeaydiklrtnqshcpfmg]+')
out = defaultdict(list)


def record(outname, **kw):
    out[outname].append({k:round(x,7) if isinstance(x,float) else x for k,x in kw.items()})


def write():
    for name,rows in out.items():
        with (BASE/(name+'.tsv')).open('w',newline='') as f:
            wr = csv.DictWriter(f, fieldnames=rows[0], delimiter='\t', lineterminator='\n')
            wr.writeheader()
            wr.writerows(rows)


def decode(raw,join):
    s = re.sub(r'<![^>]*>|<[%$]>|<@H=[^>]+>', '', raw)
    s = re.sub(r'\[[^\]]+\]','?',s).replace('{','').replace('}','')
    if join:
        s = s.replace(',','')
    return [w if LETTERS.fullmatch(w) else '' for w in re.split(r'<->|<~>|[.,]|\s+',s.strip('., '))]


def blocks(ed):
    src=ed[:2]
    book=defaultdict(list)
    hands={}
    pages=defaultdict(list)
    pg=defaultdict(set)
    for row in LINES:
        if not row[src+'_type'][1:].startswith('P'):
            continue
        p=row['page']
        m=META[p]
        q=m['Q']
        b=q+m['B']
        raw=row[src]
        words=decode(raw,ed.endswith('join'))
        if q=='T' and row[src+'_type'][1:]=='P0':
            if '<%>' in raw:
                pages[p].append((row['locus'],set()))
            if pages[p]:
                pages[p][-1][1].update(filter(None,words[int('<%>' in raw):]))
        herb=m.get('I')=='H' and m.get('L')=='B'
        if not herb and not (q=='M' and m.get('H')=='2' or q=='T' and b!='T2' and m.get('H')=='3'):
            continue
        if herb:
            assert hands.setdefault(b,m['H'])==m['H']
        pg[b].add(p)
        book[b].extend(filter(None,words[1:-1]))
    assert Counter(hands.values())=={'2':5,'3':1,'5':2}
    return book,hands,pg,pages


def rare(words,n):
    """Expected number of unique forms/within-word triples in n draws without replacement."""
    N=len(words)
    @lru_cache(None)
    def prob(count):
        return 1-math.comb(N-count,n)/math.comb(N,n)
    triples=Counter(t for w in words for t in {w[i:i+3] for i in range(len(w)-2)})
    return tuple(sum(prob(v) for v in c.values()) for c in (Counter(words),triples))


def choices(words):
    tables=defaultdict(lambda:[0,0])
    for w in words:
        for name,(pattern,left,right) in MASKS.items():
            found=re.search(pattern,w)
            if found and found[0] in (left,right):
                key=name,w[:found.start()]+'_'+w[found.end():]
                tables[key][int(found[0]==right)]+=1
    return dict(tables)


def diversity(x):
    return 2*x[0]*x[1]/(sum(x)*(sum(x)-1))


def contrast(tables,focus=None):
    """For every pair of sheets, compare probabilities at exactly the same masks."""
    measures={}
    for b,c in combinations(tables,2):
        t,u=tables[b],tables[c]
        common=[k for k in sorted(t.keys()&u.keys()) if (not focus or k[0]==focus)
                and min(sum(t[k]),sum(u[k]))>=2]
        weights=[min(sum(t[k]),sum(u[k])) for k in common]
        total=sum(weights)
        if total:
            x,y=[sum(w*diversity(block[k]) for w,k in zip(weights,common))/total for block in (t,u)]
            measures[b,c]=(x-y,len(common),total,x,y)
            measures[c,b]=(y-x,len(common),total,y,x)
    return measures


def scores(hands,data,pair=False):
    ans={}
    for h in sorted(set(hands.values())):
        labels=[b for b in hands if hands[b]==h]
        if pair:
            values=[data[b,c][0] for b in labels for c in hands if hands[c]!=h and (b,c) in data]
        else:
            values=[data[b] for b in labels]
        if not values:
            return {}
        ans[h]=mean(values)
    return ans


def layouts(hands):
    for h3 in hands:
        for h5 in combinations([b for b in hands if b!=h3],2):
            yield {b:('3' if b==h3 else '5' if b in h5 else '2') for b in hands}


def extent(d):
    return max(d.values())-min(d.values())


def perm(hands,data,pair=False):
    actual=scores(hands,data,pair)
    delta=extent(actual)
    null=[extent(scores(l,data,pair)) for l in layouts(hands)]
    return actual,delta,sum(x>=delta-1e-10 for x in null),len(null)


def controls(words,hands,n,tables):
    # Positive controls. Cycle through all possible selections for the two compressed blocks.
    count=Counter()
    for limited in combinations(hands,2):
        sim=hands.copy()
        remaining=[b for b in hands if b not in limited]
        clipped={b:{k:([sum(x),0] if x[0]>=x[1] else [0,sum(x)]) for k,x in tables[b].items()}
                 if b in limited else tables[b] for b in hands}
        vals={}
        for b in hands:
            ws=words[b]
            if b in limited:
                vocab=[w for w,_ in Counter(ws).most_common()]
                rank={w:i for i,w in enumerate(vocab)}
                ws=[vocab[rank[w]%((len(vocab)+1)//2)] for w in ws]
            vals[b]=rare(ws,n)[0]
        for label,data,pair in [('groups',vals,False),('variation',contrast(clipped),True)]:
            ranges=sorted(extent(scores(l,data,pair)) for l in layouts(sim))
            for singleton in remaining:
                assignment={b:'5' if b in limited else '3' if b==singleton else '2' for b in hands}
                s=scores(assignment,data,pair)
                tail=sum(x>=extent(s)-1e-10 for x in ranges)
                count[label,'all']+=1
                if s['5']<min(s['2'],s['3']):
                    count[label,'last']+=1
                    count[label,'pass']+=tail/len(ranges)<=0.025
    for name in ['groups','variation']:
        record('controls',method=name,total=count[name,'all'],last=count[name,'last'],passed=count[name,'pass'])


def repertoire(ed,book,hands,pg,n):
    tables={b:choices(book[b]) for b in hands}
    est={b:rare(book[b],n) for b in hands}
    for b in hands:
        N=len(book[b])
        record('blocks',edition=ed,block=b,hand=hands[b],pages=' '.join(sorted(pg[b])),
               tokens=N,types=len(set(book[b])),sample=n,groups=est[b][0],triples=est[b][1])
    contrasts=contrast(tables)
    assert len(contrasts)==56
    for t in [None,*MASKS]:
        vals=contrast(tables,t)
        for (a,b),(d,k,w,x,y) in vals.items():
            if a<b:
                record('pair',edition=ed,mask=t or 'all',a=a,b=b,frames=k,weight=w,first=x,second=y,delta=d)
        if t:
            s=scores(hands,vals,True)
            if s: record('masks',edition=ed,mask=t,pairs=len(vals)//2,**s)
    for name,data,pair in [('groups',{b:est[b][0] for b in hands},False),
                           ('triples',{b:est[b][1] for b in hands},False),('variation',contrasts,True)]:
        s,d,above,total=perm(hands,data,pair)
        record('observed',edition=ed,method=name,**s,spread=d,extreme=above,total=total,p=above/total)
        for block in hands:
            r=scores({b:h for b,h in hands.items() if b!=block},data,pair)
            record('drop',edition=ed,method=name,omit=block,**{k:r.get(k) for k in ['2','3','5']})
    if ed=='ZL':
        controls(book,hands,n,tables)


def vote(counts):
    return int(counts[1]>counts[0]) if counts[1]!=counts[0] else None


def transfer(ed,book,hands):
    # Refit profiles after leaving each donor sheet out. The same sheet is never its own test.
    donors=sorted(set(book)-set(hands))
    for drop in ['none']+donors:
        source=[choices(w for b in donors if b[0]==s and b!=drop for w in book[b]) for s in ('M','T')]
        major={key:vote([sum(t[k][i] for t in source for k in t if k[0]==key) for i in range(2)]) for key in MASKS}
        m,t=source
        keys=sorted(k for k in m.keys()&t.keys() if min(sum(m[k]),sum(t[k]))>=4
                    and None not in [vote(m[k]),vote(t[k])])
        for b in list(hands)+([drop] if drop!='none' else []):
            table=choices(book[b])
            a=Counter()
            for k in keys:
                if k not in table:continue
                x,y=vote(m[k]),vote(t[k])
                z=table[k]
                same=x==y
                a['n_same' if same else 'n_diff']+=sum(z)
                a['match' if same else 'm_votes']+=z[x]
                a['frames_same' if same else 'frames_diff']+=1
                if same:
                    a['baseline']+=z[major[k[0]]] if major[k[0]]!=None else sum(z)/2
                if drop=='none':
                    record('frames',edition=ed,block=b,hand=hands[b],mask=k[0],frame=k[1],M0=m[k][0],M1=m[k][1],
                           T0=t[k][0],T1=t[k][1],H0=z[0],H1=z[1],same=int(same))
            record('transfer',edition=ed,omit=drop,block=b,hand=hands.get(b,b[0]),
                   **{k:a[k] for k in ['frames_same','n_same','match','baseline','frames_diff','n_diff','m_votes']},
                   common=a['match']/a['n_same'] if a['n_same'] else None,
                   M=a['m_votes']/a['n_diff'] if a['n_diff'] else None)


def border(ed,pages):
    for p,pars in pages.items():
        for i in range(4,len(pars)-3):
            pairs=[]
            for (a,x),(b,y) in product(reversed(pars[i-4:i]),pars[i:i+4]):
                n=min(len(x),len(y))
                if not n:break
                pairs.append((a,b,len(x),len(y),x&y,len(x&y)/n))
            if len(pairs)!=16:continue
            val=pairs[0][-1]
            other=mean(x[-1] for x in pairs[1:])
            if pairs[0][1]=='f115r.13':
                for a,b,nx,ny,w,d in pairs:
                    record('handover',edition=ed,left=a,right=b,size1=nx,size2=ny,common=' '.join(sorted(w)),score=d)
            record('edges',edition=ed,page=p,right=pairs[0][1],nearest=val,mean_others=other,
                   gap=val-other,rank=1+sum(x[-1]>val+1e-12 for x in pairs[1:]),
                   ties=sum(abs(x[-1]-val)<1e-12 for x in pairs[1:]))


def main():
    dataset={e:blocks(e) for e in ED}
    n=min([120]+[len(book[b]) for book,hands,_,_ in dataset.values() for b in hands])
    for ed,(book,hands,pg,pages) in dataset.items():
        repertoire(ed,book,hands,pg,n)
        transfer(ed,book,hands)
        border(ed,pages)
    write()


if __name__=='__main__':
    main()
