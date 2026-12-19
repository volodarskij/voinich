"""Find parallel passages. A blank token can never be part of an anchor."""
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
import csv
import hashlib
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import iv

DIGEST = dict(ZL='bf5b6d4ac1e3a51b1847a9c388318d609020441ccd56984c901c32b09beccafc',
              IT='7f27a8b0feed8f6de0a99900df6bf912dd1d295c38e5f830bac8b41c3f536fb5')


def save(file, fields, rows):
    with (HERE/file).open('w', newline='', encoding='utf8') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(fields.split())
        writer.writerows(rows)


def blocks(tag):
    name = tag[:2]
    assert hashlib.sha256(iv.FILES[name].read_bytes()).hexdigest() == DIGEST[name]
    parts = []
    end = True
    for r in iv.read(name, join=tag.endswith('+')):
        if not r.kind.startswith('P'):
            continue
        if end or r.start or r.p != parts[-1][-1].p:
            parts.append([])
        parts[-1].append(r)
        end = r.end
    para = {}
    pages = defaultdict(list)
    for part in parts:
        key = tuple(r.name for r in part)
        assert key not in para
        w = [s for r in part for s in r.words]
        w[0] = ''
        para[key] = tuple(w)
        pages[part[0].p].extend(w)
    return para, {k:tuple(v) for k,v in pages.items()}


def triples(w):
    for i, t in enumerate(zip(w, w[1:], w[2:])):
        if all(t):
            yield i, t


def frequency(documents):
    df = Counter()
    for w in documents:
        df.update({t for i,t in triples(w)})
    return df


def chain(points):
    # Direct dynamic programming, no use of witness optimizer.
    best = []
    for i,j in sorted(points):
        prev = max((row for row in best if row[-1][0]+3<=i and row[-1][1]+3<=j),
                   default=[], key=len)
        best.append(prev+[(i,j)])
    return max(best, default=[], key=len)


def local(points, same=False, right_len=0):
    # Points lie in forward coordinates on left, scan coordinates on right.
    # Return one witness of maximum count truncated at 3.
    pts = sorted(points)
    best = []
    for n, (x,y) in enumerate(pts):
        for i,j in pts[n:]:
            m = 1 if i == x and j == y else 2
            if i-x > 69:
                break
            if m==2 and (i-x<3 or j-y<3 or j-y>69):
                continue
            if same and i+3 > (right_len-j-3 if right_len else y):
                continue
            if m > len(best):
                best = [(x,y)] if m == 1 else [(x,y),(i,j)]
            if i-x>=6 and j-y>=6:
                for u,v in pts[n+1:]:
                    if x+3<=u<=i-3 and y+3<=v<=j-3:
                        return [(x,y),(u,v),(i,j)]
    return best


def indexed_hits(docs, reverse=False, within=False):
    df = frequency(docs.values())
    index, hits = defaultdict(list), defaultdict(list)
    for b, w in docs.items():
        anchors = [(i,t) for i,t in triples(w) if df[t]<=30]
        if within:
            for i,t in anchors:
                index[t].append((b,i))
        for j,t in anchors:
            for a,i in index.get(t[::-1] if reverse else t, ()):
                if a != b or i+3<=j:
                    hits[a,b].append((i,len(w)-3-j if reverse else j))
        if not within:
            for i,t in anchors:
                index[t].append((b,i))
    return hits


def prefix(w):
    return tuple((i,s) for i,s in enumerate(w[1:7]) if s)


def name(k):
    return k if isinstance(k,str) else k[0]


def example(tag, test, a,b, docs, row, reverse):
    offset = 1 if test=='local' else 13
    coords = ' '.join(f'{x+offset},{(len(docs[b])-3-y if reverse else y)+offset}' for x,y in row)
    tokens = ' | '.join(' '.join(docs[a][x:x+3]) for x,y in row)
    return [tag,test,int(reverse),name(a),name(b),len(row),coords,tokens]


def real(tag, para, pages, records):
    starts = {k:set(prefix(w)) for k,w in para.items() if len(w)>=24}
    tails = {k:para[k][12:] for k in starts}
    checked = {(a,b):len(starts[a]&starts[b]) for a,b in combinations(tails,2)
               if len(starts[a]&starts[b]) >= 5}
    for (a,b),score in checked.items():
        records.append([tag,'prefix',0,name(a),name(b),score,'',''])
    for test, docs in [('tail', tails), ('local',pages)]:
        for reverse in [False,True]:
            hits = indexed_hits(docs,reverse,test=='local')
            counts = Counter()
            passed = 0
            longest = 0
            for (a,b), pts in hits.items():
                row = chain(pts) if test=='tail' else local(pts, a==b, len(docs[b]) if reverse else 0)
                n = len(row)
                counts[min(3,n)] += 1
                longest = max(longest,n)
                if n>=2:
                    records.append(example(tag,test,a,b,docs,row,reverse))
                if n>=3 and (a,b) in checked:
                    passed += 1
            total = len(docs)*(len(docs)-1+2*int(test=='local'))//2
            yield [tag,test,int(reverse),len(docs),total,counts[1],counts[2],counts[3],longest,
                   len(checked) if test=='tail' else '-',passed if test=='tail' else '-']


def natural(tag, left, right, examples):
    keys = [k for k in left if k in right and min(len(left[k]),len(right[k]))>=24]
    a = {k:left[k][12:] for k in keys}
    b = {k:right[k][12:] for k in keys}
    df = frequency([*a.values(),*b.values()])
    index = defaultdict(list)
    hits = defaultdict(list)
    for k,w in a.items():
        for i,t in triples(w):
            if df[t]<=30:
                index[t].append((k,i))
    for k,w in b.items():
        for j,t in triples(w):
            for src,i in index.get(t,()):
                hits[src,k].append((i,j))
    starts = [{k:set(prefix(d[k])) for k in keys} for d in (left,right)]
    counts = defaultdict(Counter)
    for x,y in product(keys,repeat=2):
        group = 'same' if x==y else 'other'
        size = min(len(left[x]),len(right[y]))
        band = '24-35' if size<36 else '36-59' if size<60 else '60+'
        s = len(starts[0][x]&starts[1][y])
        n = len(chain(hits.get((x,y),())))
        if x==y or n>=3 or s>=5:
            examples.append([tag,group,name(x),name(y),len(left[x]),len(right[y]),n,s])
        for kind in ('all',band):
            counts[group,kind].update(pairs=1,tail=n>=3,first=s>=5,both=n>=3 and s>=5)
    for key,c in counts.items():
        yield [tag,*key,c['pairs'],c['tail'],c['first'],c['both']]


def main():
    variants = {k:blocks(k) for k in ['ZL','ZL+','IT']}
    details = []
    save('inventory.tsv','text pages blocks lines slots readable_after_mask eligible tails_slots',
         ([k,len(p),len(a),sum(map(len,a)),sum(map(len,p.values())),sum(bool(s) for w in p.values() for s in w),
           sum(len(w)>=24 for w in a.values()),sum(len(w)-12 for w in a.values() if len(w)>=24)]
          for k,(a,p) in variants.items()))
    save('scan.tsv','text test reversed units pairs exactly_1 exactly_2 at_least_3 max_or_cap prefix5 both',
         (row for k,(a,p) in variants.items() for row in real(k,a,p,details)))
    save('matches.tsv','text test reversed a b score coords triples',details)
    examples = []
    save('natural.tsv','text group length pairs tail prefix5 both',
         (row for tag in ('ZL','ZL+') for row in natural(tag,variants[tag][0],variants['IT'][0],examples)))
    save('aligned.tsv','text group a b length_a length_b chain prefix',examples)


if __name__=='__main__':
    main()
