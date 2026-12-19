"""Look for Q? O (K|T) + endings in plain text, with no bound on code lengths."""
import os
import sys
import json
import csv
from collections import defaultdict, Counter
from itertools import combinations
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
LEX = ROOT.parent / 'stage61' / 'lexicon'
sys.path.insert(0,str(LEX))
cwd = Path.cwd()
try:
    os.chdir(LEX)
    import check
finally:
    os.chdir(cwd)
sys.path.insert(0,str(ROOT))

PREF = ['qok', 'ok', 'qot', 'ot']
SUFF = ['eedy', 'edy', 'eey', 'ey', 'ar', 'aiin', 'al', 'ain']
def load():
    with patch.object(check.c, 'save'):
        books = check.c.historic()
    bank = {n: [x for x in map(check.normalize, b) if check.re.fullmatch('[a-z]+', x)]
            for n,b in books.items()}
    counters = [Counter(map(check.name, check.flat(check.rows(part))))
                for part in json.loads((LEX / check.P).read_text())]
    return bank, counters

def rectangle(words, min_end=1):
    """For every Q,O,K,T, list all S making the four words. K<T removes symmetry."""
    choices = defaultdict(list)
    for word in sorted(words):
        for i in range(1,len(word)-1-min_end):
            if word[i:] not in words:
                continue
            for j in range(i+1,len(word)-min_end):
                for h in range(j+1,len(word)+1-min_end):
                    choices[word[:i], word[i:j], word[h:]].append(word[j:h])
    out = defaultdict(set)
    for (q,o,s), ks in choices.items():
        for k,t in combinations(sorted(ks),2):
            assert k != t
            out[q,o,k,t].add(s)
    return out

def ending4(endings):
    """A < B removes the second symmetry. Require A,B,D,Y nonempty."""
    options = defaultdict(list)
    for longer in sorted(endings):
        for i in range(1,len(longer)-1):
            for j in range(i+1,len(longer)):
                if longer[:i]+longer[j:] in endings:
                    options[longer[i:j],longer[j:]].append(longer[:i])
    for (d,y), stems in options.items():
        for a,b in combinations(sorted(stems),2):
            if a != b:
                yield a,b,d,y

def prefixes(key):
    q,o,k,t=key
    return (q+o+k,o+k,q+o+t,o+t)

