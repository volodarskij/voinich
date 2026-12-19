"""Exact prefix-mask search and frequency constraints. Python >=3.10, NumPy."""
import csv
import json
import sys
from functools import lru_cache
from math import sqrt
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import iv


def forced(words):
    """Induction using single-character words and penultimate forced singletons."""
    fixed, layers = set(), []
    while True:
        layer = {w[-1] for w in words if len(w) == 1 or w[-2] in fixed} - fixed
        if not layer:
            return fixed, layers
        layers.append(''.join(sorted(layer)))
        fixed |= layer


def violations(words, abc):
    """Number of invalid tokens as a function of the bitset of double starts."""
    bit = {x: 1 << i for i, x in enumerate(abc)}
    table = np.zeros(1 << len(abc), dtype=np.int32)
    for word, count in words.items():
        required = 0
        for i, ch in enumerate(reversed(word), 1):
            required |= bit[ch]
            if i % 2:
                table[required] += count
                if i < len(word):
                    table[required | bit[word[-1-i]]] -= count
    for i in range(len(abc)):  # subset zeta transform
        a = table.reshape((-1, 2, 1 << i))
        a[:, 1, :] += a[:, 0, :]
    return table


def parser(words, abc):
    """Parse all word types together, retaining token weights."""
    sizes = np.array(list(map(len, words)))
    freq = np.array(list(words.values()))
    ends = np.cumsum(sizes) - 1
    ids = np.repeat(np.arange(len(words), dtype=np.int32), sizes)
    starts = np.zeros(len(ids), dtype=bool)
    starts[ends+1-sizes] = True
    pos = np.arange(len(ids), dtype=np.int32)
    idx = {x: i for i, x in enumerate(abc)}
    chars = np.array([idx[x] for x in ''.join(words)], dtype=np.int32)
    m = len(idx)
    pairs = chars*m + np.roll(chars, -1) + m
    names = abc + [x+y for x in abc for y in abc]
    nc = len(names)

    def parse(mask, budget):
        sel = (mask >> chars & 1).astype(bool)
        reset = starts | ~np.roll(sel, 1)
        active = (pos - np.maximum.accumulate(np.where(reset, pos, 0))) % 2 == 0
        valid = ~(active[ends] & sel[ends])
        lost = int(freq[~valid].sum())
        assert lost <= budget
        ok = active & valid[ids]
        codes = np.where(sel, pairs, chars)[ok]
        rows = ids[ok]
        hi = np.bincount(codes, freq[rows], minlength=nc).astype(int)
        lo = hi
        if budget > lost:
            # Most removable copies of each code when up to K more tokens can go.
            u, cnt = np.unique(rows*nc+codes, return_counts=True)
            width = cnt.max()+1
            hist = np.bincount((u%nc)*width+cnt, freq[u//nc],
                               minlength=nc*width).reshape(nc, width)
            tails = np.cumsum(hist[:, ::-1], axis=1)[:, :-1]
            lo = hi - np.minimum(tails, budget-lost).sum(axis=1).astype(int)
        return lost, hi, lo, names
    return parse


def score(hi, lo, m):
    """Odd cuts give necessary conditions for any partition into pairs."""
    a = np.sort(lo)[::-1][::2]
    b = np.sort(hi)[::-1][1::2]
    scale = np.sqrt(np.maximum(1, a+b))
    z = (a-b)/scale
    j = z.argmax()
    # In render, each one-symbol code must have a distinct two-symbol partner.
    s = np.sort(lo[:m])[::-1]
    d = np.sort(hi[m:])[::-1][:m]
    r = (s-d)/np.sqrt(np.maximum(1, s+d))
    k = r.argmax()
    return dict(nsingle=int((lo[:m]>0).sum()), ndouble=int((lo[m:]>0).sum()),
                max_z=round(float(z[j]), 6), a=int(a[j]), b=int(b[j]),
                max_z60=round(float(np.maximum(0, (a-b-0.2*(a+b))/scale).max()), 6),
                min_l1=int(np.maximum(a-b, 0).sum()),
                single_z=round(float(r[k]), 6), s=int(s[k]), d=int(d[k]),
                single_z60=round(float(np.maximum(0, r-0.2*np.sqrt(s+d)).max()), 6))


def render_match(hi, m):
    """Minimum bottleneck for 18 single-double and eight double-double pairs."""
    s = sorted(hi[:m], reverse=True)[:18]
    d = sorted(hi[m:], reverse=True)[:34]
    def distance(x, y):
        return abs(x-y)/sqrt(max(1, x+y))

    @lru_cache(None)
    def dp(i, j, pending):
        if j == len(d):
            return 0 if i == len(s) and pending < 0 else float('inf')
        if len(d)-j < len(s)-i + int(pending >= 0):
            return float('inf')
        if pending < 0:
            best = dp(i, j+1, j)
        else:
            best = max(distance(d[pending], d[j]), dp(i, j+1, -1))
        if i < len(s):
            best = min(best, max(distance(s[i], d[j]), dp(i+1, j+1, pending)))
        return best
    return round(dp(0, 0, -1), 6)


def controls():
    keys = json.loads((HERE/'../challenge/private/key.json').read_text())
    ids = {x['id'] for x in keys if x['family'] == 'homophones'}
    trials = json.loads((HERE/'../challenge/trials.json').read_text())
    results = []
    for trial in trials:
        if trial['id'] not in ids:
            continue
        words = Counter(trial['labels'])
        for article in trial['articles']:
            words.update(article)
        abc = sorted(set(''.join(words)))
        fixed, _ = forced(words)
        parse = parser(words, abc)
        hits = []
        for subset in combinations(sorted(set(abc)-fixed), 8):
            letters = ''.join(subset)
            if any((len(w)-len(w.rstrip(letters))) % 2 for w in words):
                continue
            mask = sum(1 << abc.index(x) for x in letters)
            _, hi, lo, _ = parse(mask, 0)
            hit = dict(starts=letters, **score(hi, lo, len(abc)))
            if hit['nsingle'] <= 18 and hit['ndouble'] <= 34:
                hit['render_exact'] = render_match(hi, len(abc))
            hits.append(hit)
        compatible = [h for h in hits if h['nsingle'] <= 18 and h['ndouble'] <= 34]
        best = min(compatible, key=lambda x: x['render_exact'])
        results.append(dict(id=trial['id'], tokens=sum(words.values()),
                            masks=len(hits), fits=len(compatible), **best))
    assert len(results) == len(ids)
    return results


def write_csv(name, rows):
    with (HERE/name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    write_csv('controls.csv', controls())
    inventory, masks, summary = [], [], {}
    for book in ('ZL', 'IT'):
        data = iv.read(book, join=True)
        for part in ('all', 'H'):
            tag = book+'_'+part
            ws = [w for row in data if row.kind == 'P0' and
                  (part == 'all' or row.ill == part) for w in row.words]
            words = Counter(w for w in ws if w)
            abc = sorted(set(''.join(words)))
            n = sum(words.values())
            cap = n//100
            errors = violations(words, abc)
            parse = parser(words, abc)
            stats = dict(tokens=n, excluded_empty=len(ws)-n, types=len(words),
                         forced_layers=forced(words)[1], budget=cap,
                         min_errors_by_start={x:int(errors.reshape(-1,2,1<<i)[:,1,:].min())
                                              for i,x in enumerate(abc)})
            part_masks = []
            for raw in np.flatnonzero(errors <= cap):
                mask = int(raw)
                letters = ''.join(x for i,x in enumerate(abc) if mask & (1<<i))
                lost, hi, lo, names = parse(mask, cap)
                assert lost == errors[mask]
                item = dict(sample=tag, starts=letters or '-', lost=lost, units=int(hi.sum()))
                if not lost:
                    for code, count in sorted(zip(names, hi), key=lambda x:-x[1]):
                        if count:
                            inventory.append(dict(**item, code=code, count=count))
                for mode, lower in [('mandatory', hi), ('optional_bound', lo)]:
                    part_masks.append(dict(**item, mode=mode, **score(hi, lower, len(abc))))
            masks.extend(part_masks)
            for mode in ('strict', 'mandatory', 'optional_bound'):
                rows = [r for r in part_masks if (r['mode'] == mode or
                        (mode=='strict' and r['mode']=='mandatory' and r['lost']==0))]
                fits = [r for r in rows if r['nsingle']<=18 and r['ndouble']<=34
                        and len(r['starts'].strip('-')) <= 8]
                def best(key, choices=rows):
                    v = min(choices, key=lambda r:r[key])
                    return [v[key],v['starts'],v['lost']]
                stats[mode] = dict(masks=len(rows), at_most_52=sum(
                    r['nsingle']+r['ndouble']<=52 for r in rows),
                    min_z=best('max_z'), min_z60=best('max_z60'), min_l1=best('min_l1'),
                    fits_render=len(fits), render_z=best('single_z', fits) if fits else None,
                    render_z60=best('single_z60', fits) if fits else None)
            summary[tag] = stats
            print(tag, stats, flush=True)
    write_csv('strict_counts.csv', inventory)
    write_csv('masks.csv', masks)
    (HERE/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')


if __name__ == '__main__':
    main()
