"""Exploratory analysis. Run python3 bifolio.py, or pass the voinich path.
Uses the existing frozen out-of-fold predictions for prefix and k/t.
For lengths only, recompute the existing stage 39 out-of-quire model.
The two transcriptions share a manuscript. This is reconstruction in either
direction, not prediction of an unseen future page or a reading order.
"""
from pathlib import Path
from collections import defaultdict, Counter
import csv
import re
import sys
import os
from functools import lru_cache
os.environ['OPENBLAS_NUM_THREADS'] = '1'
import numpy as np

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
analysis = root / "analysis"
folds = ('T', 'MA', 'GFDON', 'CEBHSQIJ')  # analysis/ai33/scribe/prepare.py

def read(path):
    with path.open(encoding='utf-8') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))

def matchings(items):
    """All perfect matchings within one quire, hand and A/B group."""
    if not items:
        yield []
        return
    for j in range(1, len(items)):
        for rest in matchings(items[1:j] + items[j+1:]):
            yield [(items[0], items[j])] + rest

groups = defaultdict(dict)
for x in read(analysis / 'stage38/ink/pairs_full.tsv'):
    if x['pair'] == '1':
        pairs = groups[x['q'], x['hand'], x['lang']]
        a, b = x['a'], x['b']
        assert a != b and a not in pairs and b not in pairs
        pairs[a], pairs[b] = b, a

@lru_cache(maxsize=2)
def stroke_data(ed):
    sys.path.insert(0,str(analysis/'stage39/morph'))
    from experiment import collect, predict, MODELS
    data = collect(ed,False)
    probs = predict(data,1.0)[0][:,MODELS.index('memory')]
    if ed == 'ZL':
        check = read(analysis/'stage39/morph/heldout.tsv')
        assert [(a['line'],int(a['token1']),int(a['k'])) for a in check] == [
            (x.line,x.index+1,x.k) for x in data]
        assert np.allclose(probs,[[float(a['memory_'+str(i)]) for i in range(4)]
                                  for a in check],atol=1e-7)
    positions = defaultdict(list)
    for i,x in enumerate(data):
        language, hand, illustration = (v[1] for v in x.features[0])
        pos = re.match('f[0-9]+',x.side)[0]
        positions[x.q,hand,language,illustration,pos].append(i)
    return np.array([x.k for x in data]),probs,positions,data

def original_data(ed,task):
    data = analysis / 'memory/sequence' / ed
    rows = read(data / 'events.tsv')
    y = np.array([int(x['y']) for x in rows])
    with np.load(data / 'inputs.npz') as inputs:
        assert np.array_equal(inputs['y'], y)
        assert np.array_equal(inputs['id'], [x['id'] for x in rows])
        assert np.array_equal(inputs['fold'], [next(k for k, s in enumerate(folds)
                                                    if x['q'] in s) for x in rows])
    # train.py trains with fold != k, scores with fold == k. The base path
    # has no memory. Average both initializations, taking the "line" slice.
    with np.load(data / 'base.npz') as base:
        p = base['p'][:, 0].astype(float).mean(0)
    assert np.allclose(p.sum(1), 1)
    p /= p.sum(1, keepdims=True)
    positions = defaultdict(list)
    for i, x in enumerate(rows):
        if x['task'] != str(task):
            continue
        leaf = re.match('f[0-9]+', x['page_id'])[0]
        positions[x['q'], x['hand_id'], x['lang'], x['ill'], leaf].append(i)
    return y,p,positions

def probe(ed, task, full, writer, opposite=False):
    name = ('kt','prefix','strokes')[task]
    y,p,positions = stroke_data(ed)[:3] if task==2 else original_data(ed,task)
    labels = np.eye(p.shape[1])[y]
    rng = np.random.default_rng(20261213)
    draws = np.zeros(99999)
    histogram = np.array([1], dtype=object)
    true, other, pair_scores, n_examples, sample_sizes = [], [], [], [], []
    pooled, correct_base, correct_true, correct_pool = [], 0, 0, 0
    totals = defaultdict(lambda:np.zeros(4,dtype=int))
    bit_gain = defaultdict(float)
    by_quire = defaultdict(list)
    for (q, h, lang), partners in groups.items():
        # Restrict to a common illustration type, e.g. exclude f1r in A.
        ill = {'T': 'S', 'M': 'B'}.get(q, 'H')
        members = {a: positions[q, h, lang, ill, a] for a in partners}
        n = min([32] + [len(v) for v in members.values()])
        assert n > 0 and len(members) >= 4
        sample_sizes.append(n)
        d = {}
        for a, ix in members.items():
            gains = {}
            controls = []
            n_examples.append(len(ix))
            def gain(factor):
                return np.log2(factor[y[ix]] / (p[ix] @ factor)).mean()
            for b, jx in members.items():
                if opposite and ((int(a[1:]) < int(partners[a][1:])) ==
                                 (int(b[1:]) < int(partners[b][1:]))):
                    continue
                if a == b:
                    continue
                # See sequence/donor.py. In the sensitivity check all donor
                # events enter with total weight n, versus the first n only.
                j = jx if full else jx[:n]
                factor = (n * labels[j].mean(0) + 4) / (n * p[j].mean(0) + 4)
                gains[b] = gain(factor)
                if b == partners[a]:
                    true_factor = factor
                    correct_base += int((p[ix].argmax(1) == y[ix]).sum())
                    correct_true += int(((p[ix]*factor).argmax(1) == y[ix]).sum())
                else:
                    controls.append([labels[j].mean(0), p[j].mean(0)])
            obs, exp = np.mean(controls,axis=0)
            pool_factor = (n * obs + 4)/(n * exp + 4)
            pooled.append(gain(pool_factor))
            correct_pool += int(((p[ix]*pool_factor).argmax(1)==y[ix]).sum())
            if task == 2:
                data = stroke_data(ed)[3]
                for scope, idx in [('M+T' if q in 'MT' else 'A-G',ix),
                                   ('qok',[i for i in ix if data[i].stem=='qok']),
                                   ('da',[i for i in ix if data[i].stem=='d']),
                                   ('da M',[i for i in ix if q=='M' and data[i].stem=='d'])]:
                    bit_gain[scope] += np.log2(true_factor[y[idx]]/(p[idx]@true_factor)).sum()
                    totals[scope] += np.array([len(idx)]+[
                        ((p[idx]*f).argmax(1)==y[idx]).sum()
                        for f in (1,pool_factor,true_factor)])
            for b, g_b in gains.items():
                # Also recompute the comparison set under each alternative.
                d[a, b] = g_b - np.mean([g for v, g in gains.items() if v != b])
            v = gains.pop(partners[a])
            true.append(v)
            other.append(np.mean(list(gains.values())))
            by_quire[q].append(d[a, partners[a]])
            writer.writerow([ed, name, 'opposite' if opposite else ('all' if full else 'first'),
                             q, h, lang, ill, a, partners[a], len(ix), n, v,
                             other[-1], pooled[-1], d[a, partners[a]]])
        def scores(pairs):
            return [(d[a, b] + d[b, a]) / 2 for a, b in pairs]
        pair_scores.extend(scores([(a,b) for a,b in partners.items() if a < b]))
        # Permute both directions together. Convolution gives exact counts
        # of positive pairs. Draw from the same null for the mean bit gain.
        counts, sums = Counter(), []
        for m in matchings(list(members)):
            if any((a, b) not in d for a, b in m):
                continue
            values = scores(m)
            counts[sum(v > 0 for v in values)] += 1
            sums.append(sum(values))
        histogram = np.convolve(histogram, np.array(
            [counts[k] for k in range(len(members)//2+1)], dtype=object))
        draws += rng.choice(sums, size=draws.size)
    diff = np.subtract(true, other)
    assert np.isclose(np.mean(diff), np.mean(pair_scores))
    wins = sum(v > 0 for v in pair_scores)
    p_count = sum(histogram[wins:]) / sum(histogram)
    p_mean = (1 + sum(draws >= sum(pair_scores) - 1e-10)) / (1 + len(draws))
    print(ed, name, 'all weighted' if full else 'first n',
          'positions',sum(n_examples),'donor n',min(sample_sizes),max(sample_sizes))
    print('  gain vs base, equal leaf weights: partner %.6f others %.6f difference %.6f'
          % (np.mean(true), np.mean(other), np.mean(diff)))
    print('  pooled others %.6f partner vs pooled %.6f; top-1 base %d pooled %d partner %d'
          % (np.mean(pooled), np.mean(true)-np.mean(pooled), correct_base, correct_pool, correct_true))
    for scope, counts in sorted(totals.items()):
        print('  %s N %d top-1 base %d pooled %d partner %d gain/position %.6f'
              % (scope,*counts,bit_gain[scope]/counts[0]))
    print('  better directions %d/%d, better bifolios %d/%d, exact one-sided p %.7f'
          % (sum(diff>0), len(diff), wins, len(pair_scores), p_count))
    print('  one-sided Monte Carlo p (mean gain) %.6f, matching count %d' %
          (p_mean, sum(histogram)))
    print('  by quire', ' '.join('%s=%.5f' % (q, np.mean(v))
                                for q,v in sorted(by_quire.items())))
    return np.array(pair_scores) > 0

if __name__ == '__main__':
    with Path(__file__).with_name('leaves.tsv').open('w',encoding='utf-8',newline='') as out:
        writer = csv.writer(out,delimiter='\t',lineterminator='\n')
        writer.writerow('edition task sample quire hand lang ill leaf partner positions n partner_gain other_gain pooled_gain difference'.split())
        for task in (1, 0, 2):
            for full in (False, True):
                wins = [probe(ed, task, full, writer) for ed in ('ZL','IT')]
                print('  positive in both readings', np.sum(wins[0] & wins[1]))
        print('Sensitivity: only opposite halves of the quire qualify as donors.')
        for ed in ('ZL','IT'):
            probe(ed, 1, False, writer, opposite=True)
