"""Exploratory searches after confirmation, plus small enumeration checks."""
from sensitivity import *
from itertools import product
from types import SimpleNamespace

def adjacent_final_m(rows):
    groups=defaultdict(list)
    for r in rows:groups[r.p].append(len(r.words))
    med={p:np.median(l) for p,l in groups.items()}
    items=[];examples=[]
    for r in rows:
        if len(r.words)<2 or r.cuts[-1]!='.' or not r.words[-2] or not r.words[-1] or r.end:continue
        items.append(dict(p=r.p,first=r.start,head=len(r.words)>med[r.p],
                          positive=r.words[-1].endswith('m'),target=r.words[-2].endswith('m')))
        if items[-1]['positive'] and items[-1]['target']:
            examples.append(dict(name=r.name,hand=r.hand,bifolio=fol(r.p)['bifolio'],raw=r.raw))
    return exact_contact(items),examples

def check_dp():
    rng=np.random.default_rng(535)
    for _ in range(45):
        rows=[]
        for i in range(9):
            end=bool(rng.random()<.14)
            start=not i or rows[-1].end or bool(rng.random()<.15)
            w=rng.choice(['dam','daiin','am','okey','dar','dam','am',''])
            words=['or']*(i%3+1)+[str(w)]
            rows.append(SimpleNamespace(p='f1r',line=i+1,start=start,end=end,words=words))
        med=np.median([len(r.words) for r in rows])
        for onlyd in (False,True):
            def valid(r):return bool(r.words[-1]) and not r.end
            def movable(r):return valid(r) and (not onlyd or parse(r.words[-1])[0]=='d')
            def group(r):return ('d',) if onlyd else (r.start,len(r.words)>med)
            def counts(xs):return Counter(group(r) for r,m in zip(rows,xs) if movable(r) and m)
            def score(xs):return sum(xs[i-1]*xs[i] for i,r in enumerate(rows) if i and valid(rows[i-1]) and movable(r) and crosses(rows[i-1],r))
            orig=[int(r.words[-1].endswith('m')) for r in rows]
            ref=counts(orig)
            assignments=product(*[(0,1) if movable(r) else (m,) for r,m in zip(rows,orig)])
            hits=np.array([score(xs) for xs in assignments if counts(xs)==ref])
            got=vertical(rows,onlyd)
            assert got['observed']==score(orig)
            assert np.isclose(got['p'],np.mean(hits>=score(orig)))
            assert np.isclose(got['expected'],np.mean(hits))
            assert np.isclose(got['sd'],np.std(hits))
    print('90 exhaustive checks on small examples passed')

def check_permutation():
    # Compare exact H4 against the saved empirical mean in units of its Monte Carlo error.
    results=load('test-zl-perm.tsv')
    exact=load('contact-exact.tsv')[0]
    mc=next(x for x in results if x['test']=='4.d-r-a')
    assert int(exact['hits'])==int(mc['observed'])
    assert abs(float(exact['expected'])-float(mc['expected']))<4*float(mc['sd'])/np.sqrt(9999)
    print('exact versus randomized H4 passed')

if __name__=='__main__':
    check_dp()
    check_permutation()
    res=[];examples=[]
    for book in ('ZL','IT'):
        for pilot in (True,False):
            rows=data(pilot,book)
            x,a=adjacent_final_m(rows)
            split='pilot' if pilot else 'test'
            res.append(dict(book=book,split=split,**x))
            examples.extend(dict(book=book,split=split,**item) for item in a)
    write('adjacent-m.tsv',res)
    write('adjacent-examples.tsv',examples)
