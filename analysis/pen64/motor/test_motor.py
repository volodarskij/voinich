"""Reproduce the two conditional randomization tests in PLAN.md."""
import sys
sys.dont_write_bytecode = True
from collections import defaultdict
from pathlib import Path
import csv, hashlib, re
import numpy as np
D = Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage30'))
import iv
B = 9999
FAMILIES = {'e':r'e+', 'i':r'i+', 'ch':r'[cs]h'}

def form(word, family):
    matches = list(re.finditer(FAMILIES[family], word))
    if len(matches) != 1:
        return None
    m = matches[0]
    return (word[:m.start()] + '_' + word[m.end():], int(m.group() != family))

def sample(rows, family):
    observations, lines, strata = [], [], defaultdict(list)
    for r in rows:
        at = {}
        for j in range(1,len(r.words)-1):
            t = form(r.words[j], family)
            if t:
                idx = len(observations)
                observations.append((r.p, r.name, j+1, r.words[j], *t))
                at[j] = idx
                strata[r.p,t[0]].append(idx)
        edges = {d:[(at[j],at[j+d]) for j in at if j+d in at
                   and all(x=='.' for x in r.cuts[j:j+d]) and all(r.words[j:j+d+1])]
                 for d in (1,2)}
        if any(edges.values()):
            lines.append((list(at.values()),edges))
    return observations, lines, strata

def test(rows, book, fam, seed, audit):
    obs, lines, strata = sample(rows, fam)
    rng = np.random.default_rng(seed)
    y = np.array([x[-1] for x in obs], dtype=np.int8)
    sk = np.array([x[-2] for x in obs])
    p = np.zeros(len(obs))
    # Within each (page, skeleton) draw. Each row is a whole shuffled book.
    v = np.tile(y, (B,1))
    for group in strata.values():
        p[group] = y[group].mean()
        if 0 < p[group[0]] < 1:
            v[:,group] = rng.permuted(np.broadcast_to(y[group], (B,len(group))), axis=1)
    results = []
    for lag in (1,2):
        centered = np.zeros(B)
        expected = 0.
        pairs = []
        for ids, by_lag in lines:
            if not by_lag[lag]:
                continue
            ls = sk[ids]
            ly = y[ids]
            eligible = ls[:,None] != ls[None,:]
            if not eligible.any():
                continue
            agree = ly[:,None] == ly[None,:]
            rate = agree[eligible].mean()
            scores = eligible * (agree - rate)
            # Distinct eligible tokens in different locations are exchangeable under H_line.
            vary = 0 < rate < 1
            if vary:
                indexes = np.arange(len(ids))
                perm = rng.permuted(np.broadcast_to(indexes,(B,len(ids))),axis=1)
            for i,j in by_lag[lag]:
                if vary:
                    centered += scores[perm[:,ids.index(i)],perm[:,ids.index(j)]]
                if sk[i] != sk[j]:
                    pairs.append((i,j))
                    expected += rate
                    audit.append([book,fam,lag,obs[i][1],*obs[i][2:],*obs[j][2:],
                                  int(y[i]==y[j]),rate,p[i]*p[j]+(1-p[i])*(1-p[j])])
        a,b = np.array(pairs).T
        n = len(a)
        k = int((y[a]==y[b]).sum())
        page_exp = p[a]*p[b]+(1-p[a])*(1-p[b])
        page_dist = np.zeros(B,dtype=int)
        for i,j in pairs:
            page_dist += v[:,i] == v[:,j]
        for mode, exp, null in [('line',expected,centered),
                                ('page_skeleton',page_exp.sum(),page_dist-page_exp.sum())]:
            delta = k-exp
            pv = float((1 + (null>=delta-1e-8).sum())/(B+1))
            result = dict(book=book, family=fam,lag=lag,control=mode,seed=seed,
                          tokens=len(obs),pairs=n,matched=k,observed_pct=round(100*k/n,3),
                          expected_n=round(float(exp),3),expected_pct=round(float(100*exp/n),3),
                          delta_pp=round(float(100*delta/n),3),
                          null_sd_pp=round(float(100*null.std()/n),3),p=pv,p_bonf3=min(1.,round(pv*3,5)))
            results.append(result)
    return results

def write(name, columns, records):
    with (D/name).open('w',newline='') as f:
        out = csv.writer(f, delimiter='\t',lineterminator='\n')
        out.writerow(columns)
        out.writerows(records)

def main():
    assert form('qokeedy','e')==('qok_dy',1)
    assert form('qokedy','e')==('qok_dy',0)
    assert form('daiin','i')==('da_n',1)
    assert form('shey','ch')==('_ey',1)
    assert form('chey','ch')==('_ey',0)
    assert form('chedychey','e') is None
    results, audit = [], []
    for k,book in enumerate(('ZL','IT')):
        rows = [r for r in iv.read(book) if r.kind.startswith('P')]
        for c,fam in enumerate(FAMILIES):
            results.extend(test(rows,book,fam,64000+100*k+c,audit))
    write('results.tsv',results[0].keys(),[r.values() for r in results])
    write('pairs.tsv','book family lag line pos1 word1 skeleton1 variant1 pos2 word2 skeleton2 variant2 match expected_line expected_page'.split(),audit)
    for file in ('PLAN.md','test_motor.py','results.tsv','pairs.tsv'):
        print(hashlib.sha256((D/file).read_bytes()).hexdigest(),file)
    for path in [Path(iv.__file__),*iv.FILES.values()]:
        print(hashlib.sha256(path.read_bytes()).hexdigest(),path.relative_to(D.parents[2]))

if __name__ == '__main__':
    main()
