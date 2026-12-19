"""Enumerate six-word keys with one Latin letter per sign and possible homophones."""
import json
import os
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEX = HERE.parents[1] / 'stage61' / 'lexicon'
os.chdir(LEX)
sys.path.insert(0, str(LEX))
from check import setup, alpha, P, flat, rows, top, name

mac, other = setup()
latin = set(mac + other)
assert len(latin) == 51269 and set(''.join(latin)) == set(alpha[:23])
counts = Counter(w for part in json.loads(P.read_text()) for w in flat(rows(part)))
freq = top(counts.elements())
lookup = {name(w): w for w in freq}
six = [lookup[s] for s in 'qokeedy qokedy oteedy qokar qotaiin qokey'.split()]
signs = sorted(set().union(*six))
assert len(signs) == 11 and all(len(set(w)) == len(w) for w in six)
more = [lookup['qokeey']] + [w for w in freq if w not in six and
                             name(w) != 'qokeey' and set(w) <= set(signs)]
def read(w,k):
    return ''.join(k[t] for t in w)

def enumerate_keys(order):
    # All signs inside a given seed word are distinct. Their images need not be.
    indices = []
    assigned = set()
    for i in order:
        w = six[i]
        common = [j for j,t in enumerate(w) if t in assigned]
        idx = defaultdict(list)
        for word in sorted(latin):
            if len(word) == len(w):
                idx[''.join(word[j] for j in common)].append(word)
        indices.append((w, common, idx))
        assigned.update(w)
    def visit(i,k):
        if i == len(indices):
            yield read(signs,k)
            return
        w, common, idx = indices[i]
        for word in idx.get(''.join(k[w[j]] for j in common), ()):
            yield from visit(i+1, {**k,**dict(zip(w,word))})
    return list(visit(0,{}))

keys = sorted(enumerate_keys([5,1,0,2,3,4]))
assert len(keys) == len(set(keys)) and keys == sorted(enumerate_keys([1,5,0,3,2,4]))
maps = [dict(zip(signs,k)) for k in keys]
assert all(all(read(w,k) in latin for w in six) for k in maps)
pool = set(range(len(keys)))
passed = {w:{j for j,k in enumerate(maps) if read(w,k) in latin} for w in more}
collisions = [len(k)-len(set(k)) for k in keys]
diff = {j for j,k in enumerate(maps) if k['e'] != k['ee']}

def summary(ok):
    return (len(ok),min((collisions[j] for j in ok), default='-'),len(ok&diff),
            min((collisions[j] for j in ok&diff), default='-'))
print('signs',*signs)
print('six, min collisions, e != ee, min collisions given e != ee', *summary(pool))
print('collision counts', sorted(Counter(collisions).items()))
print('word frequency alone cumulative min_collisions cumulative_distinct_e_ee min_collisions_distinct_e_ee')
ok = pool
for w in more:
    ok = ok & passed[w]
    print(name(w), freq[w], len(passed[w]), *summary(ok))
for lim in (0, 3, 4):
    candidates = [w for w in more if len(w)>=lim]
    if pool.intersection(*(passed[w] for w in candidates)):
        print('all accepted for length >=',lim)
        continue
    for n in range(1,len(candidates)+1):
        dead = [c for c in combinations(candidates,n) if not pool.intersection(*(passed[w] for w in c))]
        if dead:
            print('shortest rejected additions of length >=',lim, 'count', len(dead),
                  'examples', ['+'.join(map(name,c)) for c in dead[:10]])
            break
print('Top 50, readable outside six',len(more),sum(freq[w] for w in more))
for label,ids in [('all',pool), ('injective',{j for j in pool if not collisions[j]}),
                  ('qokeey',passed[more[0]]), ('qokeey, e != ee',passed[more[0]] & diff)]:
    score=lambda j: (sum(j in passed[w] for w in more),
                     sum(freq[w] for w in more if j in passed[w]),-collisions[j])
    j=max(sorted(ids),key=score)
    print(label,'best hit types, their tokens, minus collisions',score(j),'max tokens independently',
          max(score(i)[1] for i in ids))
    print(keys[j],*[read(w,maps[j]) for w in six+more[:1]])
    print('rejected',*[name(w)+'='+read(w,maps[j]) for w in more if j not in passed[w]])
with (HERE/'keys.tsv').open('w') as f:
    print('collisions', 'hits20', 'tokens20', 'eq_ee', *signs, *map(name,six+more), sep='\t', file=f)
    for j,k in enumerate(maps):
        print(collisions[j], sum(j in passed[w] for w in more),
              sum(freq[w] for w in more if j in passed[w]), int(j not in diff),
              *keys[j], *(read(w,k) if read(w,k) in latin else '-' for w in six+more), sep='\t', file=f)
import re
def numeral(w):
    return len(w) >= 3 and re.fullmatch('m{0,3}(cm|cd|d?c{0,3})(xc|xl|l?x{0,3})(ix|iu|u?i{0,3})',w)
print('readings all: ',sorted({read(six[0],maps[i]) for i in ok}))
print('all with at least one Roman numeral in seed:',sum(any(numeral(read(w,maps[i])) for w in six) for i in ok))
keep = {i for i in pool if not any(numeral(read(w,maps[i])) for w in six)}
print('After rejecting canonical Roman numerals >= 3 letters (u=v)',len(keep))
nonroman = {w:{j for j in passed[w] if not numeral(read(w,maps[j]))} for w in more}
for w in more:
    keep &= nonroman[w]
    print(name(w),*summary(keep))
    if not keep:
        break
def mask(group):
    return sum(1 << i for i in group)
valid = {i for i in pool if not any(numeral(read(w,maps[i])) for w in six)}
bits = {w:mask(nonroman[w]) for w in more}
for label,keep in [('no numerals',valid),('no numerals and distinct e,ee',valid&diff)]:
    start = mask(keep)
    def matches(group):
        active=start
        for w in group: active &= bits[w]
        return active.bit_count()
    for n in range(1,len(more)+1):
        dead = [c for c in combinations(more,n) if matches(c)==0]
        if dead:
            print(label,'shortest rejected additions of size',n,'count',len(dead))
            for c in dead[:3]:
                print(' '.join(map(name,c)), [matches(c[:i]+c[i+1:]) for i in range(len(c))])
            break
