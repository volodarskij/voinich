"""Verify every address and motif independently, including ambiguous edit sites."""
from collections import Counter
import math
from itertools import combinations, product
from run import ED, G, DATA, HERE, lexicon, assign, hall, read, leaf, np

def steps(x,y):
    if len(x)==len(y):
        d=[a+'/'+b for a,b in zip(x,y) if a!=b]
        return d[0] if len(d)==1 else None
    if abs(len(x)-len(y))==1:
        s,t=sorted((x,y),key=len)
        for i,z in enumerate(t):
            if s==t[:i]+t[i+1:]:return '+'+z
    return None

def exact_match(pools):
    # Dynamic programming over bit masks of words already assigned.
    possible={0}
    for l in set().union(*pools):
        possible|={mask|1<<i for mask in possible for i,s in enumerate(pools) if l in s}
    return (1<<len(pools))-1 in possible

def test_shape():
    v=['ab','ac','db','dc','eab','eac','edb','edc']
    _,m=lexicon(v)
    assert Counter(z['dimension'] for z in m.values())=={2:6,3:1}
    _,m=lexicon(['a','aa','b','ba'])
    assert len(m)==1 # only the second gap produces ba
    _,m=lexicon(['a','aa','aaa','ab'])
    assert len(m)==0
    assert assign([{'a','b'},{'a'}])==['b','a']
    v=np.array(list(product(range(8),repeat=4)),dtype=np.uint16)
    assert not hall(v).any() # four words and only three leaves
    v=np.random.default_rng(108).integers(0,32,(6500,4))
    expected=[exact_match([{k for k in range(5) if x>>k&1} for x in rr]) for rr in v]
    assert np.array_equal(expected,hall(v))

def check():
    words=[r['label'] for r in read(G/'nodes.tsv')]
    possible,motifs=lexicon(words)
    assert possible=={(x,y):steps(x,y) for x,y in combinations(words,2) if steps(x,y)}
    net={tuple(sorted((r['source'],r['target']))) for r in read(G/'similar.tsv')}
    address={}
    for e in ED:
        address[e]={(r['id']+':'+str(i+1)):(w,',' in (' '+r['cuts']+' ')[i:i+2])
                     for r in read(DATA/(e+'_test_gold.tsv')) for i,w in enumerate(r['words'].split())}
    marked={}
    for row in read(HERE/'addresses.tsv'):
        w=row['word'];scope=row['scope'];positions=row['addresses'].split()
        assert len({leaf(t) for t in positions})==int(row['leaves'])
        look=[address[e] for e in (ED if scope=='both' else [scope])]
        for token in positions:
            got=[t[token.rstrip('?')] for t in look]
            assert all(x==w for x,_ in got)
            assert any(q for _,q in got)==token.endswith('?')
        marked[row['id'],w,scope]=positions
    for scope in [*ED,'both']:
        look=[address[e] for e in (ED if scope=='both' else [scope])]
        alladd={a for a in look[0] if all(a in l and l[a][0]==look[0][a][0] for l in look)}
        full=Counter((look[0][a][0],a) for a in alladd)
        found={(w,x.rstrip('?')) for (_,w,s),t in marked.items() if s==scope for x in t}
        assert found=={(w,a) for w,a in full if w in {key[1] for key in marked}}
    baseline=Counter(possible.values())
    hits=Counter(possible[t] for t in set(possible)&net)
    predicted=0;complete=0;matched=0;same=0;certain=0
    rows=read(HERE/'motifs.tsv')
    assert len(rows)==len(motifs)
    for row in rows:
        vv=row['words'].split()
        edges={tuple(sorted((x,y))) for i,x in enumerate(vv) for j,y in enumerate(vv) if (i^j).bit_count()==1}
        assert len(edges)==int(row['total'])
        assert len(edges&net)==int(row['active'])
        assert int(edges<=net)==int(row['complete'])
        assert set(row['missing'].split())=={'/'.join(e) for e in edges-net}
        assert tuple(sorted(edges)) in motifs
        for scope in [*ED,'both']:
            pools=[marked[row['id'],w,scope] for w in vv]
            leaves=[{leaf(t) for t in p} for p in pools]
            ok=exact_match(leaves)
            assert sum(map(bool,pools))==int(row[scope+'_present'])
            assert ok==bool(int(row[scope+'_distinct']))
            proof=row[scope+'_proof'].split()
            if ok:
                assert len(proof)==len(vv)==len(set(map(leaf,proof)))
                assert all(a in p for a,p in zip(proof,pools))
            else:assert not proof
        assert set(row['shared_leaves'].split())==set.intersection(*leaves)
        if len(vv)==4:
            choose=Counter(possible[e] for e in edges)
            predicted+=math.prod(math.comb(hits[k],n)/math.comb(baseline[k],n) for k,n in choose.items())
            if edges<=net:
                complete+=1;matched+=int(ok);same+=int(bool(row['shared_leaves']))
                certain+=exact_match([{leaf(t) for t in p if not t.endswith('?')} for p in pools])
    s1,s2=read(HERE/'scores.tsv')
    assert complete==int(s1['actual'])==int(s2['n'])
    assert matched==int(s2['actual'])
    assert abs(predicted-float(s1['expected']))<.10
    print('Pair edits, cubes, assignments and all occurrences verified.')
    print('Analytical expectation',predicted,'distinct',matched,'same leaf',same,'without uncertain addresses',certain)
if __name__=='__main__':test_shape();check()
