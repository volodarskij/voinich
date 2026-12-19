"""Small direct checks independent of the vectorized suffix and parser logic."""
from collections import Counter
from itertools import product
import numpy as np
from parity import parser, violations, render_match

abc = list("abc")
ws = Counter({''.join(w): i%3+1 for n in range(1,7)
              for i,w in enumerate(product(abc,repeat=n))})
parse = parser(ws,abc)
for mask, lost in enumerate(violations(ws,abc)):
    selected = {c for i,c in enumerate(abc) if mask & (1<<i)}
    valid = []
    bad = 0
    for word,n in ws.items():
        i = 0
        codes = Counter()
        while i<len(word):
            j = i + 1 + (word[i] in selected)
            codes[word[i:j]] += 1
            i = j
        if i>len(word):
            bad += n
        else:
            valid.extend([codes]*n)
    assert bad == lost
    _, hi, lo, names = parse(mask,int(lost)+7)
    for code, a, b in zip(names, hi, lo):
        counts = sorted((row[code] for row in valid),reverse=True)
        assert a == sum(counts) and b == sum(counts[7:])
s = list(range(10,28))
d = s+[100,100]*8
assert render_match(np.array(s+d),18) == 0
assert render_match(np.array([10]*18+[1]*34),18) == round(9/np.sqrt(11),6)
print("OK")
