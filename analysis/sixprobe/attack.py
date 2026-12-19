"""Diagnostic for Latin texts and word lists. No network or third party packages."""
from pathlib import Path
import argparse
import re
from collections import Counter, defaultdict
from grid import check, LEX, ROOT, load
from five import rankings, split
from sixth import candidates
from follow import enumerate_transfers
import sys
import os

def seeds(words):
    cwd=Path.cwd()
    try:
        sys.path.insert(0,str(ROOT/'flexible'))
        import enumerate_keys as ek
    finally:
        os.chdir(cwd)
    target=[tuple(re.findall('iin|ee|.',x)) for x in ek.SEEDS]
    shapes=set(map(check.shape,target))
    index=defaultdict(list)
    for w in sorted(words):
        if not 5<=len(w)<=12:continue
        for seq in ek.all_splits(w):
            sig=check.shape(seq)
            if sig in shapes:index[sig].append(seq)
    keys=list(ek.candidates([target[i] for i in [5,1,0,2,3,4]],index))
    hits=Counter(ek.decode(tuple('qok')+('ee','y'),k) for k in keys)
    print('six keys',len(keys),'also qokeey',sum(n for v,n in hits.items() if v in words),'readings',sorted(hits.items())[:20])

    import json
    ms=Counter(w for p in json.loads((LEX / check.P).read_text()) for w in check.flat(check.rows(p)))
    seven=target+[tuple('qok')+('ee','y')]
    found=[k for k in keys if ek.decode(seven[-1],k) in words]
    for k in found[:5]:
        print('seven', [ek.decode(w,k) for w in seven],sorted(k.items()))
        remaining=[w for w in ms if w not in seven and set(w)<=k.keys()]
        good=[w for w in remaining if ek.decode(w,k) in words]
        print('additional',len(good),'of',len(remaining),'types,',sum(ms[w] for w in good),'of',sum(ms[w] for w in remaining),'tokens')
        print('misses', [(''.join(w),ek.decode(w,k),ms[w]) for w in sorted(remaining,key=lambda w:-ms[w]) if w not in good][:8])
        from extend import maximize
        if len(found)<=5:
            print('best 50',list(maximize(k,ek.top(list(ms.elements())),words)))

def main():
    parser=argparse.ArgumentParser(description='Test fixed Voynich families against Latin UTF-8 word lists or text.')
    parser.add_argument('paths',nargs='*',type=Path)
    parser.add_argument('--replace',action='store_true',help='Use only the supplied files.')
    args=parser.parse_args()
    words=set()
    if not args.replace:
        bank,_=load()
        words.update(w for b in bank.values() for w in b)
    for path in args.paths:
        words.update(re.findall('[a-z]+',check.normalize(path.read_text(encoding='utf-8'))))
    if not words: parser.error('No words to test.')
    print('forms',len(words))
    seeds(words)
    tails=split(words)
    groups,strict,free=rankings(tails)
    print('max stems for 4 linked, 5 linked, 5th independent',max(map(len,groups.values()),default=0),
          max((r[0] for r in strict),default=0),max((r[0] for r in free),default=0))
    different=max((r[0] for r in candidates(tails,14,True)),default=0)
    print('max distinct eody after 5th independent, target 13 / 14',different)
    new={'eo':('e','o'),'eeo':('ee','o'),'eed':('ee','d'),'eeody':('ee','o','d','y')}
    fits=enumerate_transfers(tails,14,13,new)
    print('survivors',len(fits),'merged',sum(r[7] for r in fits))
    if fits:
        print('max rows among survivors',dict(zip(new,map(max,zip(*(r[8:] for r in fits))))))
if __name__=='__main__':main()
