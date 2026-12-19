"""Cross-check data, pair counts, independent arithmetic and permutation constraints."""
import math
from collections import defaultdict
import numpy as np
import links as m


def close(x, y):
    assert math.isclose(float(x), float(y), abs_tol=1e-10), (x, y)


def real_data():
    states, lookup = {}, defaultdict(dict)
    for r in m.read('results/states.tsv'):
        if r['ed'] in m.ED and r['q'] == 'T' and r['fold'] == '0':
            values = [float(r['emit' + str(j)]) for j in range(1, 5)]
            ex = [math.exp(v - max(values)) for v in values]
            states[r['page'], r['ed'], int(r['para'])] = [v / sum(ex) for v in ex]
    for r in m.read('alignment/pairs.tsv'):
        if r['strict'] == '1' and (r['page'], 'ZL', int(r['zl'])) in states:
            lookup[r['page']][int(r['zl'])] = int(r['it'])
    assert len(lookup) == 23 and sum(map(len, lookup.values())) == 264
    estimates = defaultdict(list)
    totals = defaultdict(int)
    for page, z_to_i in lookup.items():
        valid = {}
        for d in range(1, 5):
            valid[d] = [(a, a+d) for a in z_to_i
                        if all(z_to_i.get(a+j) == z_to_i[a]+j for j in range(1, d+1))]
        if not valid[4]:
            assert page == 'f111v'
            continue
        for d, pairs in valid.items():
            totals[d] += len(pairs)
            for ed in m.ED:
                def profile(at):
                    return states[page, ed, at if ed == 'ZL' else z_to_i[at]]
                s = [1 - math.dist(profile(a), profile(b))**2 / 2 for a, b in pairs]
                estimates[ed, d].append(sum(s)/len(s))
    assert list(totals.values()) == [227, 198, 173, 149]
    avg = {key: sum(vals)/len(vals) for key, vals in estimates.items()}
    for row in m.read(m.HERE / 'lags.tsv'):
        if row['sample'] == 'all':
            ed, d = row['ed'], int(row['lag'])
            close(row['similarity'], avg[ed, d])
            close(row['pairs'], totals[d])
    tests = sorted(m.read(m.HERE / 'tests.tsv'), key=lambda row: float(row['p']))
    assert len(tests) == 12
    adjusted = 0
    for i, t in enumerate(tests):
        s = [avg[t['ed'], d] for d in range(1, 5)]
        stats = dict(block=s[0]-s[2], alternation=(3*(s[1]-s[2])+s[3]-s[0])/4,
                     lag=sum((val-sum(s)/4)**2 for val in s))
        close(t['obs'], stats[t['stat']])
        prob = (1+int(t['hits']))/(1+int(t['draws']))
        close(t['p'], prob)
        adjusted = max(adjusted, min(1., (len(tests)-i)*prob))
        close(t['holm12'], adjusted)


def permutations():
    rng = np.random.default_rng(86420)
    for _, _, _, runs, fixed, x in m.profiles():
        sim = 1 - .5 * ((x[:, None] - x[None, :]) ** 2).sum(axis=-1)
        raw = np.arange(len(x))
        for mode in m.SCHEMES:
            perm = m.permutations(runs, fixed, mode, rng, 80)
            assert np.all(perm[:, fixed] == raw[fixed])
            for run in runs:
                assert np.all(np.sort(perm[:, run], axis=1) == run)
                if mode == 'local_swap':
                    movable = run[~fixed[run]]
                    for i in range(0, len(movable), 2):
                        pair = movable[i:i+2]
                        assert np.all(np.sort(perm[:, pair], axis=1) == pair)
            if max(map(len, runs)) < 5:
                continue
            scores = m.scores(sim, m.edges(runs), perm)
            for i, order in enumerate(perm[:3]):
                for d in range(1, 5):
                    s = [sim[order[a],order[b]] for r in runs for a,b in zip(r, r[d:])]
                    np.testing.assert_allclose(scores[i,:,d-1], np.mean(s, axis=0))


def synthetic():
    # Order-independent similarity cannot distinguish an overall reversal.
    d = np.arange(1., 5.)
    close(m.contrasts(0.9 - .05*d - .01*d**2)[2], 0.)
    close(m.contrasts(np.array([0., 1., 0., 1.]))[2], 1.)
    close(m.contrasts(np.ones(4))[0], 0.)
    seq = np.array([0., 0., 0., 1., 1., 1.])
    sim = 1 - (seq[:, None]-seq[None, :])**2
    idx = np.arange(len(seq))
    score = m.scores(sim[:, :, None], m.edges([idx]), np.stack([idx, idx[::-1]]))
    np.testing.assert_allclose(score[0], score[1])
    close(m.contrasts(score[0,0])[1], 0.8)
    np.testing.assert_allclose(m.holm([.3,.001,.1,.11]), [.3,.004,.3,.3])


if __name__ == '__main__':
    synthetic()
    permutations()
    real_data()
    print('OK')
