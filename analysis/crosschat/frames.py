"""Look up repeated frames across bifolios. No fitted vocabulary or graph needed."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import csv
import re
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'stage38'))
from source import fol, read

DRAWS = 9999
SEED = 20261213

def analyse(ed, join=False):
    # Every occurrence is an individual token. Non-variable words use length -1.
    skeleton, count, pools, frames = [], [], defaultdict(list), defaultdict(list)
    for row in read(ed, join=join):
        if row.kind != 'P0':
            continue
        sheet = fol(row.p)['bifolio']
        assert sheet
        start = len(skeleton)
        for word in row.words:
            m = re.fullmatch(r'(.*a)(i*)n', word)
            if m:
                pools[row.p, m[1]].append(len(skeleton))
            skeleton.append(m[1]+'*n' if m else word)
            count.append(len(m[2]) if m else -1)
        for j in range(1, len(row.words)-1):
            t = start+j
            if count[t] < 0 or row.cuts[j-1:j+1] != ['.', '.']:
                continue
            key = tuple(skeleton[t-1:t+2])
            if all(key):
                frames[key].append((sheet,row,j,t))

    # When a neighbour also has the selected ending, permute it consistently
    # at every occurrence of the same position in overlapping windows.
    pairs = [(a,b) for group in frames.values() for a,b in combinations(group,2)
             if a[0] != b[0]]
    needed = {x[3]+d for pair in pairs for x in pair for d in (-1,0,1)}
    lengths = {i: np.full(DRAWS+1,count[i],dtype=np.int16) for i in needed}
    rng = np.random.default_rng(SEED)
    for ids in pools.values():
        if not needed.intersection(ids):
            continue
        v = np.array([count[i] for i in ids], dtype=np.int16)
        perm = rng.permuted(np.broadcast_to(v,(DRAWS,len(ids))),axis=1)
        for k,id_ in enumerate(ids):
            if id_ in lengths:
                lengths[id_][1:] = perm[:,k]
    diff = np.zeros(DRAWS+1, dtype=int)
    same = np.zeros_like(diff)
    result = {}
    def extra(item, side):
        _,r,j,_ = item
        k = j+2*side
        if 0 <= k < len(r.words) and r.cuts[min(k,j+side)] == '.':
            return r.words[k]
        return ''
    def extension(a,b,side):
        u,v = extra(a,side),extra(b,side)
        return ('yes' if u == v else 'no') if u and v else 'unknown'
    def rowdata(item):
        sheet,r,j,i = item
        return (sheet,r.name,' '.join(r.words[j-1:j+2]),1+j,count[i])
    for a,b in pairs:
        i,j = a[3],b[3]
        match = (lengths[i-1] == lengths[j-1]) & (lengths[i+1] == lengths[j+1])
        varied = lengths[i] != lengths[j]
        diff += match & varied
        same += match & ~varied
        if match[0] and varied[0]:
            u,v = rowdata(a),rowdata(b)
            # If a transcriber split a preceding word, the ordinal may change.
            key = u[:3]+v[:3]
            assert key not in result
            result[key] = (u+v+(extension(a,b,-1),extension(a,b,1)))
    assert len(result)==diff[0]
    tails = list(result.values())
    tested = sum(x[-2:]!=('unknown','unknown') for x in tails)
    extended = sum('yes' in x[-2:] for x in tails)
    print(ed,'join' if join else 'split','same',same[0],'different',diff[0],
          'extendible',tested,'extended',extended,
          'shuffled varying mean %.2f interval %d..%d' %
          (diff[1:].mean(),*np.quantile(diff[1:],[.025,.975])))
    return result

if __name__ == '__main__':
    with (HERE/'frames.tsv').open('w',encoding='utf-8',newline='') as stream:
        w = csv.writer(stream,delimiter='\t',lineterminator='\n')
        w.writerow('edition weak_separator both sheet1 line1 text1 index1 i1 sheet2 line2 text2 index2 i2 extends_left extends_right'.split())
        for join in (False,True):
            records = {ed:analyse(ed,join) for ed in ('ZL','IT')}
            common = records['ZL'].keys() & records['IT'].keys()
            print('agreed line pairs and triples',len(common),'distinct frames',
                  len({re.sub(r'i*n$', '*n',k[2].split()[1])+' '+k[2].split()[0]+' '+k[2].split()[2] for k in common}))
            for ed,rr in records.items():
                for key in sorted(rr):
                    w.writerow([ed,'join' if join else 'split',int(key in common),*rr[key]])
