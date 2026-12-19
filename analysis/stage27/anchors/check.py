"""Exact word matching in two IVTFF editions of MS 408. Run with Python 3 and NumPy."""
from pathlib import Path
import csv, re, json, math, hashlib, itertools
from collections import Counter, defaultdict
import numpy as np

HERE = Path(__file__).resolve().parent
FILES = [HERE.parents[2]/'data/ZL3b-n.txt', HERE.parent/'IT2a-n.txt']
SEED = 40827

def read(name):
    with (HERE/name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t'))

def write(name, rows):
    with (HERE/name).open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def clean(s):
    return re.sub(r'<![^>]*>|<@[^>]*>|<[%$]>', '', s).strip()

def words(s, split=True):
    # Keep an unreadable word in its original slot, so no new neighbours are created.
    s = re.sub(r'<[-~]>', '.', clean(s)).replace(',', '.' if split else '')
    return tuple(w if re.fullmatch('[a-z]+',w) else '?' for w in s.split('.') if w)

class Book:
    def __init__(self, path, split=True):
        self.raw, self.p, self.meta, self.types = {}, defaultdict(dict), {}, {}
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if h := re.match(r'^<([^.,>]+)>\s+<!',line):
                self.meta[h[1]] = dict(re.findall(r'\$(\w)=([^ >]+)',line))
            if not (m := re.match(r'^<([^.,>]+)\.(\d+),.(..)>\s+(.*)',line)):continue
            f, num, kind, s = m.groups()
            key=f+'.'+num
            assert key not in self.raw
            self.raw[key], self.types[key] = clean(s),kind
            if kind == 'P0':
                assert not s.rstrip().endswith('/')
                self.p[f][key] = words(s,split)
    def hits(self, f, w):
        return [k for k,seq in self.p.get(f,{}).items() if w in seq]

def flip(f):
    return f.translate(str.maketrans('rv','vr'))

def eligible(r):
    return r['mapping'] in ('position','numbered') and r['zl3b']==r['it2a'] and bool(re.fullmatch('[a-z]+',r['zl3b']))

def selected(name, books):
    pairs = []
    for r in read(name):
        if not eligible(r):continue
        if name.startswith('holdout') and r['fragment'] not in {'8','40','113'}:continue
        assert all(b.types[r['locus']]=='Lf' and b.raw[r['locus']]==r['zl3b'] for b in books),r
        pairs.append(r)
    return pairs

def match_tables(sets, books):
    rows=[]
    for group,pairs in sets.items():
        for r in pairs:
            w,f=r['zl3b'],r['herbal']
            row=dict(series=group,id=r['fragment'],label_position=r['locus'],word=w,picture=f,reverse=flip(f),visual=r['visual'])
            for b,edition in zip(books,['ZL','IT']):
                for name,side in [('picture',f),('reverse',flip(f))]:
                    match=b.hits(side,w)
                    row[edition+'_'+name]=','.join(match) or ('-' if b.p.get(side) else 'NA')
                row[edition+'_reverse_first']=int(w in next(iter(b.p[flip(f)].values()))) if b.p.get(flip(f)) else 'NA'
                row[edition+'_P0_loci']=','.join(k for page in b.p for k in b.hits(page,w)) or '-'
            rows.append(row)
    write('matches.tsv',rows)
    return rows

def zones(b,f):
    """Predefined sensitivity family for the *exploratory* search, not a confirmatory test."""
    pages = list(b.meta)
    i=pages.index(f)
    targets = [('same',f),('reverse',flip(f))]+[(f'offset{k:+}',pages[i+k]) for k in [-2,-1,1,2]]
    for name,side in targets:
        seq=list(b.p.get(side,{}).values())
        yield name+'_first',set(seq[0]) if seq else set()
        yield name+'_last',set(seq[-1]) if seq else set()
        yield name+'_any',set(itertools.chain.from_iterable(seq))

def distribution(matrix):
    # Exact distribution over all n! permutations, including repeated target pages.
    n=len(matrix)
    counts={0:Counter({0:1})}
    for i in range(n):
        step=defaultdict(Counter)
        for mask,small in counts.items():
            for j in range(n):
                if mask & (1<<j):continue
                child=step[mask|(1<<j)]
                for k,num in small.items(): child[k+int(matrix[i,j])]+=num
        counts=step
    d=counts[(1<<n)-1]
    assert sum(d.values())==math.factorial(n)
    return dict(sorted(d.items()))

def measure(books,pairs,perm=100000):
    # The same permutation is used across editions. Each hit must be in both.
    usable=[r for r in pairs if all(b.p.get(flip(r['herbal'])) for b in books)]
    n=len(usable)
    table={}
    for i,r in enumerate(usable):
        data=[dict(zones(b,r['herbal'])) for b in books]
        for zone in data[0]:
            vocab=data[0][zone]&data[1][zone]
            m=table.setdefault(zone,np.zeros((n,n),np.int8))
            m[i,:]=[s['zl3b'] in vocab for s in usable]
    raw={key:int(m.trace()) for key,m in table.items()}
    d=distribution(table['reverse_first'])
    hit=raw['reverse_first']
    rng=np.random.default_rng(SEED)
    groups=[np.array([i for i,s in enumerate(usable) if s['pharma']==page])
            for page in sorted(set(r['pharma'] for r in usable))]
    summary={}
    for local in (False,True):
        count=family=0
        for start in range(0,perm,5000):
            inds=np.tile(np.arange(n),(min(5000,perm-start),1))
            for g in groups if local else [np.arange(n)]:
                inds[:,g]=rng.permuted(inds[:,g],axis=1)
            observed={key:m[np.arange(n),inds].sum(axis=1) for key,m in table.items()}
            count+=int((observed['reverse_first']>=hit).sum())
            family+=int((np.maximum.reduce(list(observed.values()))>=hit).sum())
        summary['within_pharma_page' if local else 'unrestricted']={
            'trials':perm,'reverse_first_ge':count,'maximum_ge':family,
            'maximum_rate':(family+1)/(perm+1)}
    # A separate local check: replace each label by an agreed Lf on the same page.
    # This preserves page-specific vocabulary and allows replacements outside the sample.
    prob=np.array([1.])
    label_pools={}
    for r in usable:
        labels=[w for k,w in books[0].raw.items() if k.split('.')[0]==r['pharma']
                and all(b.types.get(k)=='Lf' and b.raw.get(k)==w for b in books)
                and re.fullmatch('[a-z]+',w)]
        eligible_words=set.intersection(*(set(next(iter(b.p[flip(r['herbal'])].values()))) for b in books))
        possible=[w for w in labels if w in eligible_words]
        p=len(possible)/len(labels)
        prob=np.convolve(prob,[1-p,p])
        label_pools[r['fragment']]=dict(size=len(labels),matching=possible)
    return dict(n=n,counts=raw,exact_permutations=d,raw_tail=sum(v for k,v in d.items() if k>=hit)/sum(d.values()),
                seed=SEED,sensitivity=summary,local_label_pools=label_pools,
                independent_replacement_tail=float(prob[hit:].sum()))

def f1r(books):
    audit=[]
    for b,edition in zip(books,['ZL','IT']):
        tags=Counter(v for k,v in b.types.items() if k.startswith('f1r.'))
        candidate=('daiin','okaiin','or')
        occurrences=[k for page in b.p.values() for k,seq in page.items()
                     if any(seq[i:i+3]==candidate for i in range(len(seq)-2))]
        audit.append(dict(edition=edition,tags=tags,three_word_phrase_P0=occurrences,
                          endings={k:w for k,w in b.raw.items() if k.startswith('f1r.') and b.types[k]=='Pt'},
                          proposed_anchors={k:b.raw[k] for k in ['f15v.1','f68r3.11','f41v.1','f2r.1','f2r.8']}))
    return audit

def main():
    output={'hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in FILES}}
    for split in [True,False]:
        books=[Book(p,split) for p in FILES]
        base=selected('image_pairs.tsv',books)
        other=selected('holdout_pairs.tsv',books)
        if split:
            rows=match_tables(dict(exploration=base,additional=other),books)
            assert len(base)==14 and len(other)==3
            print([(x['id'],x['word'],x['ZL_picture'],x['ZL_reverse'],x['IT_reverse']) for x in rows])
        output['split' if split else 'join']=dict(
            exploration=measure(books,base),additional=measure(books,other,perm=1000)['counts'],
            first_page=f1r(books))
    (HERE/'tests.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(output['split']['exploration'],indent=2))

if __name__=='__main__':
    main()
