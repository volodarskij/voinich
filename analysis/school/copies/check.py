"""Независимая сверка перебора с перебором всех пятёрок индексов."""
from itertools import combinations
from copies import Row, chains, matches, leaf_counts

for words in ("abc","abcdefg","abcdefgh","aaaaaaaaa","aabccddefgh", "ab_cd_ef", "abc___de"):
    w = tuple(s if s != '_' else '' for s in words)
    expected = [tuple(w[i] for i in indices) for indices in combinations(range(len(w)), 5)
                if indices[-1] - indices[0] <= 6 and all(w[i] for i in indices)]
    assert sorted(chains(w)) == sorted(expected)
r = Row(1,'1','A','f1r.1',tuple('abcdefg'))
q = Row(2,'2','B','f2r.1',tuple('axcdefz'))
for rows, prediction in [
    ([r,q], (1,1)), ([r,q._replace(leaf=1)], (0,0)),
    ([r,q._replace(hand='1')], (0,0)), ([r,r,q,q], (1,1)),
    ([r,q._replace(words=tuple('axcdefz')[1:])], (0,0))
]:
    assert matches(rows,leaf_counts(rows)) == prediction
print('OK')
