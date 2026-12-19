"""Recount all directed occurrences independently and check permutation strata."""
from collections import Counter
import csv
from run import HERE, EDITIONS, read, nodes, pairs, indices, np

def verify():
    train = {ed:read(ed,'train') for ed in EDITIONS}
    lex = {w:i for i,w in enumerate(nodes(train))}
    with (HERE/'edges.tsv').open(encoding='utf8') as f:
        edges = list(csv.DictReader(f, delimiter='\t'))
    with (HERE/'validation.tsv').open(encoding='utf8') as f:
        metrics = list(csv.DictReader(f, delimiter='\t'))
    demo = [{'tokens':'aa b aa b bb cc aa aa'.split(), 'cuts':'...,...', 'leaf':'f1', 'id':'f1r.1'}]
    test_lex = {'aa':0,'bb':1,'cc':2}
    assert set(pairs(demo, test_lex)) == {('bb','cc'), ('cc','aa'), ('aa','aa')}
    assert indices(demo, test_lex, 'line')[1].tolist() == [2,3,4]
    for ed in EDITIONS:
        rows = read(ed,'test')
        lookup = {r['id']:r for r in rows}
        known = Counter((a,b) for r in train[ed] for a,b in zip(r['tokens'],r['tokens'][1:]))
        occurrences = [(r['id'],j,(a,b)) for r in rows for j,(a,b) in enumerate(zip(r['tokens'],r['tokens'][1:])) if a in lex and b in lex]
        seen = set()
        for edge in [e for e in edges if e['ed']==ed]:
            pair = edge['source'],edge['target']
            locations = edge['addresses'].split()
            assert len(locations)==int(edge['n'])
            assert known[pair]==int(edge['train_n'])
            folios = set()
            count = 0
            for addr in locations:
                k,i = addr.split(':')
                j = int(i)-1
                r = lookup[k]
                assert tuple(r['tokens'][j:j+2])==pair
                if addr==locations[0]:
                    assert r['words']==edge['example']
                assert (k,j,pair) not in seen
                seen.add((k,j,pair))
                folios.add(r['leaf'])
                count += r['cuts'][j]==','
            assert len(folios)==int(edge['leaves']) and count==int(edge['uncertain'])
        assert seen==set(occurrences)
        assert [int(r['known']) for r in metrics if r['ed']==ed and r['scope']=='all']==[sum(pair in known for _,_,pair in occurrences)]*3
        for scheme in ('ends1','line','ends2'):
            tok,left,_,_,groups = indices(rows,lex,scheme)
            eligible = [(r,j) for r in rows for j,w in enumerate(r['tokens']) if w in lex]
            assert [(tok[k],tok[k+1]) for k in left]==[(lex[a],lex[b]) for _,_,(a,b) in occurrences]
            movable = {i for ids in groups.values() for i in ids}
            assert len(movable)==sum(map(len,groups.values()))
            assert movable=={i for i,(r,j) in enumerate(eligible) if 0<j<len(r['tokens'])-1}
            for ids in groups.values():
                if scheme=='line':
                    assert len({eligible[k][0]['id'] for k in ids})==1
                else:
                    n=int(scheme[-1])
                    assert len({(r['leaf'],r['tokens'][j][:n],r['tokens'][j][-n:]) for r,j in map(eligible.__getitem__,ids)})==1
    print('All adjacency locations, counts, graph positions, and exchangeability groups verified.')

if __name__=='__main__':
    verify()
