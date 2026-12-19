"""Recover exact label units and the address of every tested group. No external parser."""
from pathlib import Path
import sys,csv,re,hashlib,itertools,functools
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import core
from core import SIG,data,flat,units
def table(f,h,items):core.write(HERE/f,h,items)
def read(f):return core.read(HERE/f)
def glyphs(s):return units(s,True)
def eva(s):
    out={v:k for k,v in core.DIGRAPHS.items()}
    return ''.join(out.get(k,k) for k in s)
def pg(a):return a.split('.')[0]
def short(a):return a.split('#')[0]
def cleanroom(t):
    # Reproduce the choices documented for Averyanov tests 32 and 34.
    t=re.sub(r'\[([^:\]]*):[^\]]*\]',lambda m:m[1],t)
    t=re.sub(r'\[[^]]*\]',' ',t)
    t=re.sub(r'\{[^}]*\}','',t)
    t=re.sub(r'@\d+;','#',t)
    return [(j,w.strip()) for j,w in enumerate(re.split('[.,]',t),1) if re.fullmatch('[a-z]+',w.strip())]
@functools.lru_cache(None)
def original(ed):return {a:(raw,s) for a,(typ,raw,s) in data(ed).items() if pg(a) in SIG and typ.startswith('L')}
def groups():
    # Keep both versions. Clear, full labels retain all legible glyphs, including ligatures.
    variants={}
    for ed in core.FILES:
        d=original(ed);assert len(d)==299
        variants['paper' if ed=='ZL' else 'paperIT']={a+'#'+str(j):w for a,(raw,s) in d.items() for j,w in cleanroom(raw)}
        variants['plain'+ed]={a+'#'+str(j):w for a,(raw,s) in d.items() for j,w in enumerate(re.split('[.,]',s),1) if w and '?' not in w}
        variants[ed]={a:flat(s) for a,(_,s) in d.items() if '?' not in s and flat(s)}
    both={a:w for a,w in variants['ZL'].items() if variants['IT'].get(a)==w}
    variants['agree']=both
    variants['one']={a:w for a,w in both.items() if all(not re.search('[.,]',original(ed)[a][1]) for ed in core.FILES)}
    return variants
@functools.lru_cache(None)
def cells():
    path=HERE/'naibbe.csv'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='4e7cfd54b7ec66515d39a51e11ec97e8e19b643b0b189124eebc3982e707dcec'
    t=defaultdict(dict)
    with path.open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            role,deck,letter=row['code'].split('_')
            assert re.fullmatch('[a-z]+',row['glyphs'])
            t[role][deck,letter]=row['glyphs']
    assert all(len(q)==138 for q in t.values())
    return t
def decode():
    book=defaultdict(list)
    for (a,x),u in cells()['prefix'].items():
        for (b,y),v in cells()['suffix'].items():
            book[u+v].append((u,v,x+y,a,b))
    return book
def main():
    variants=groups()
    book=decode()
    single=defaultdict(set)
    for (a,x),w in cells()['unigram'].items():single[w].add(x)
    tests,summary,rows,choices,obs=[],[],[],[],[]
    for name,pool in variants.items():
        for a,w in pool.items():
            raw=original('IT' if name.endswith('IT') else 'ZL')[short(a)][0]
            vals=book.get(w,[])
            pairs=sorted(set(t[2] for t in vals))
            rows.append((name,a,raw,w,glyphs(w),len(glyphs(w)),len(vals),len(pairs),' '.join(pairs),' '.join(sorted(single.get(w,[])))))
            choices.extend((name,a,w,*t) for t in vals)
        n=len(pool);lens=list(map(lambda w:len(glyphs(w)),pool.values()))
        locs=Counter(map(short,pool))
        seen=Counter(w in book for w in pool.values())
        sorts=Counter(len(set(g[2] for g in book.get(w,[]))) for w in pool.values())
        summary.append((name,n,len(set(pool.values())),len(locs),sum(k>1 for k in locs.values()),max(lens),sum(lens)/n,seen[True],sorts[1],sum(w in single for w in pool.values()),sum(w in book or w in single for w in pool.values())))
        for p in SIG:
            v=[w for a,w in pool.items() if pg(a)==p];obs.append((name,p,len(v),len(set(v)),sum(w in book for w in v)))
    for a,(raw,z) in original('ZL').items():
        rt,ti=original('IT')[a]
        p=[w for j,w in cleanroom(raw)]
        tests.append((a,raw,rt,len(p),' '.join(p),flat(z),flat(ti),int(a in variants['agree']),int(flat(z) in book),int(flat(ti) in book)))
    model=[]
    for name in ['prefix','suffix','unigram']:
        c=cells()[name]
        model.append((name,len(c),len(set(c.values())),min(map(len,map(glyphs,c.values()))),max(map(len,map(glyphs,c.values()))),len({j for (i,j),v in c.items() if v.startswith('o')})))
    table('model.tsv','role entries different shortest longest letters_with_o',model)
    print('book',len(book),'pairs',sum(len(g)>1 for g in book.values()),'cells',model)
    table('labels.tsv','address rawZL rawIT n_paper paper ZL IT agree possible_ZL possible_IT',tests)
    table('literal.tsv','set id raw EVA units length ways n_readings readings single',rows)
    table('literal_paths.tsv','set id EVA prefix suffix reading left_table right_table',choices)
    table('literal_summary.tsv','set n types addresses split max mean two unique single either',summary)
    table('literal_pages.tsv','set page n types two',obs)
    assert len(variants['paper'])==344 and len(tests)==299
if __name__=='__main__':main()
