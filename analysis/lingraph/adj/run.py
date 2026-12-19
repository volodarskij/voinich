"""Directed graph of observed adjacencies, and transfer from outside T."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import re
import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / 'experts' / 'data'
EDITIONS = ('ZL', 'IT')
N_SHUFFLES = 4999

def read(ed, part):
    with (DATA / f'{ed}_{part}_gold.tsv').open(encoding='utf8') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    assert len({r['id'] for r in rows}) == len(rows)
    for r in rows:
        r['leaf'] = re.match(r'^f\d+', r['id']).group()
        r['tokens'] = r['words'].split()
        assert len(r['tokens']) == len(r['cuts']) + 1 and set(r['cuts']) <= {'.', ','}
    return rows

def write(name, rows):
    with (HERE / f'{name}.tsv').open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0], delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def nodes(training):
    counts = [Counter(w for r in rows for w in r['tokens'][1:-1] if len(w) >= 2)
              for rows in training.values()]
    return sorted(w for w,n in (counts[0] & counts[1]).items() if n >= 12)

def pairs(rows, lex):
    pairs = defaultdict(list)
    for r in rows:
        t = r['tokens']
        for j, (a,b) in enumerate(zip(t,t[1:])):
            if a in lex and b in lex:
                pairs[a,b].append((r, j))
    return pairs

def edges(ed, training, test):
    rows = []
    for (a,b), obs in sorted(test.items()):
        r, _ = obs[0]
        rows.append(dict(ed=ed, source=a, target=b, n=len(obs),
            leaves=len({x['leaf'] for x,_ in obs}), train_n=len(training.get((a,b), ())),
            uncertain=sum(x['cuts'][i]==',' for x,i in obs),
            addresses=' '.join(x['id'] + ':' + str(i+1) for x,i in obs), example=r['words']))
    return rows

def indices(test, lex, scheme):
    # Eligible adjacent positions are fixed even after any permitted permutation.
    groups = defaultdict(list)
    words, left, sure, leaves = [], [], [], []
    for r in test:
        t = r['tokens']
        for j,w in enumerate(t):
            if w not in lex:
                continue
            idx = len(words)
            words.append(lex[w])
            if 0 < j < len(t)-1:
                if scheme == 'line':
                    group = r['id']
                else:
                    width = {'ends1':1, 'ends2':2}[scheme]
                    group = r['leaf'], w[:width], w[-width:]
                groups[group].append(idx)
            if j+1 < len(t) and t[j+1] in lex:
                left.append(idx)
                sure.append(r['cuts'][j]=='.')
                leaves.append(r['leaf'])
    return np.array(words), np.array(left), np.array(sure), np.array(leaves), groups

def test_transfer(ed, training, test, lex, scheme, seed):
    v = len(lex)
    known = np.zeros(v*v, dtype=bool)
    certain = np.zeros_like(known)
    for (a,b), obs in training.items():
        k = lex[a]*v+lex[b]
        known[k] = True
        certain[k] = any(r['cuts'][j]=='.' for r,j in obs)
    tok, left, sure, leaves, groups = indices(test,lex,scheme)
    def score(arr):
        a,b = arr[:,left],arr[:,left+1]
        k = a*v+b
        ok = known[k]
        return np.stack((ok,ok & (a!=b),certain[k] & sure), axis=1)
    orig = score(tok[None])[0]
    rng = np.random.default_rng(seed)
    can = np.zeros(len(tok),dtype=bool)
    sizes = defaultdict(list)
    for g in groups.values():
        if len(set(tok[g])) > 1:
            can[g] = True
            sizes[len(g)].append(g)
    bysize = [np.array(gs) for gs in sizes.values()]
    simulated, leaf_totals = [], np.zeros_like(orig[0],dtype=int)
    for start in range(0,N_SHUFFLES,150):
        n = min(150,N_SHUFFLES-start)
        arr = np.tile(tok,(n,1))
        for idx in bysize:
            arr[:,idx] = rng.permuted(np.broadcast_to(tok[idx],(n,*idx.shape)),axis=2)
        values = score(arr)
        simulated.append(values.sum(axis=2))
        leaf_totals += values[:,0,:].sum(axis=0)
    sims = np.concatenate(simulated)
    assert len(sims)==N_SHUFFLES
    wins = sum(orig[0,leaves==l].sum()*N_SHUFFLES > leaf_totals[leaves==l].sum()
               for l in np.unique(leaves))
    records = []
    for i,scope in enumerate(('all','distinct','certain')):
        q = sims[:,i]
        n = int(orig[i].sum())
        count = len(left)
        lo,hi = np.quantile(q,[.025,.975])
        records.append(dict(ed=ed,scheme=scheme,scope=scope,n=count,
            movable=int(np.sum(can[left] | can[left+1])),known=n,
            mean=round(q.mean(),4),lo=round(float(lo),3),hi=round(float(hi),3),delta_pp=round(100*(n-q.mean())/count,4),
            p=(1+int(np.sum(q>=n)))/(1+N_SHUFFLES) if i==0 else '',holm='',
            leaf_wins=int(wins) if i==0 else '',seed=seed))
    return records

def main():
    train = {ed:read(ed,'train') for ed in EDITIONS}
    lex = {w:i for i,w in enumerate(nodes(train))}
    assert len(lex)==154
    ee,gg = [],[]
    for i,ed in enumerate(EDITIONS):
        test = read(ed,'test')
        assert len({r['leaf'] for r in test})==12
        assert not {r['leaf'] for r in test} & {r['leaf'] for r in train[ed]}
        tr,te = pairs(train[ed],lex), pairs(test,lex)
        ee.extend(edges(ed,tr,te))
        for j,s in enumerate(('ends1','line','ends2')):
            out = test_transfer(ed,tr,test,lex,s,33517+10*i+j)
            assert out[0]['n']==sum(map(len,te.values()))
            assert out[0]['known']==sum(len(obs) for k,obs in te.items() if k in tr)
            gg.extend(out)
    top = 0.
    tests = sorted((r for r in gg if r['scope']=='all'),key=lambda r:r['p'])
    for j,r in enumerate(tests):
        top = min(1.,max(top,(len(tests)-j)*r['p']))
        r['holm'] = round(top,5)
    write('edges',ee)
    write('validation',gg)

if __name__ == '__main__':
    main()
