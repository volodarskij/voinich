"""Hierarchical empirical model of the next word. Reads only training text."""
from pathlib import Path
import csv
import hashlib
import re
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
GRID = [1, 4, 16, 64, 256, 1024]


def labels():
    with (BASE / "lingraph/out/nodes.tsv").open(encoding="utf-8") as f:
        assert f.readline().split("\t", 1)[0] == "label"
        words = [s.split("\t", 1)[0] for s in f]
    assert len(words) == 154 and words == sorted(set(words)) and min(map(len, words)) >= 2
    return words


def training(ed, words):
    index = {v: i for i,v in enumerate(words)}
    items = {}
    seen = set()
    with (BASE / f"experts/data/{ed}_train_gold.tsv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            key = r["id"]
            assert key not in seen
            seen.add(key)
            leaf = int(re.match(r"f(\d+)", key)[1])
            a = items.setdefault(leaf, np.zeros((len(words), len(words)), dtype=np.int64))
            tokens = r["words"].split()
            assert len(tokens)-1 == len(r["cuts"]) and set(r["cuts"]) <= {".", ","}
            for x,y in zip(tokens, tokens[1:]):
                if x in index and y in index:
                    a[index[x], index[y]] += 1
    leaves = np.array(sorted(items))
    counts = np.stack([items[k] for k in leaves])
    assert len(leaves) == 85
    return leaves, counts


def blocks(names):
    u = np.asarray(names)
    return (u[:,None] == u[None,:]).astype("d")


def tables(count, words):
    """Expand group totals back onto (left, right) word cells."""
    n = len(words)
    assert count.shape == (n, n) and (count >= 0).all()
    same_right = [np.ones((n,n)), blocks([v[:1] for v in words]),
                  blocks([v[:2] for v in words]), np.eye(n)]
    same_left = [blocks([v[-1:] for v in words]),
                 blocks([v[-2:] for v in words]), np.eye(n)]
    base = count.sum(axis=0, keepdims=True) + .5
    totals = [base] + [group @ count for group in same_left]
    return [[t @ right for right in same_right] for t in totals]


def step(t, j, alpha):
    """Probability of the next target prefix conditional on the parent prefix."""
    p = t[0][j+1] / t[0][j]
    for row in t[1:]:
        p = (row[j+1] + alpha*p)/(row[j] + alpha)
    return p


def fit(count, words, alphas):
    t = tables(count, words)
    p = np.prod([step(t, j, a) for j,a in enumerate(alphas)], axis=0)
    assert np.isfinite(p).all() and (p>0).all()
    np.testing.assert_allclose(p.sum(1), 1, atol=1e-12, rtol=0)
    return p


def select(counts, words):
    order = np.random.default_rng(17501).permutation(len(counts))
    folds = np.empty(len(order), dtype=int)
    dev = np.zeros((3,len(GRID)))
    all_counts = counts.sum(axis=0)
    for k, ids in enumerate(np.array_split(order, 5)):
        folds[ids] = k
        hold = counts[ids].sum(axis=0)
        train = all_counts - hold
        t = tables(train, words)
        for j in range(3):
            for i,a in enumerate(GRID):
                dev[j,i] -= (hold*np.log2(step(t,j,a))).sum()
    dev /= all_counts.sum()
    alpha = [min(GRID, key=lambda a: (row[GRID.index(a)], -a)) for row in dev]
    return alpha,dev,folds


def write(name, rows):
    with (HERE/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def selftest():
    w = ["aa", "ab", "abb", "ac", "bc"]
    C = np.zeros((len(w),len(w)),dtype=int)
    np.testing.assert_allclose(fit(C,w,[1,4,16]), 1/len(w))
    C[1,2],C[2,1],C[3,4],C[4,4]=2,5,8,1
    ag = [4,16,1]
    result = fit(C,w,ag)
    for i,x in enumerate(w):
        for j,y in enumerate(w):
            value = 1.
            for k,a in enumerate(ag):
                cols = [b for b,v in enumerate(w) if y[:k] == v[:k]]
                target = [b for b in cols if k==2 and b==j or k!=2 and w[b][:k+1]==y[:k+1]]
                p = (C[:,target].sum()+.5*len(target))/(C[:,cols].sum()+.5*len(cols))
                for width in (1,2,None):
                    ids = [b for b,v in enumerate(w) if (x==v if width is None else v[-width:]==x[-width:])]
                    p=(C[np.ix_(ids,target)].sum()+a*p)/(C[np.ix_(ids,cols)].sum()+a)
                value*=p
            assert abs(result[i,j]-value)<1e-12


def main():
    assert hashlib.sha256((HERE/"PLAN.md").read_bytes()).hexdigest()==(HERE/"PLAN.sha256").read_text().split()[0]
    selftest()
    w = labels()
    grid,summary,splits=[],[],[]
    for ed in ("ZL","IT"):
        leaves, counts = training(ed,w)
        alpha,dev,folds = select(counts,w)
        p = fit(counts.sum(0),w,alpha)
        check=0.
        for k in range(5):
            train = counts[folds!=k].sum(0)
            valid = counts[folds==k].sum(0)
            check -= (valid*np.log2(fit(train,w,alpha))).sum()/counts.sum()
        assert abs(check-dev.min(1).sum()) < 1e-12
        for j,name in enumerate(("first","second","rest")):
            for i,v in enumerate(GRID):
                grid.append(dict(ed=ed,stage=name,alpha=v,bits=dev[j,i],selected=int(alpha[j]==v)))
        totals=counts.sum(axis=(1,2))
        splits.extend(dict(ed=ed,leaf=int(leaf),fold=int(fold),n=int(n)) for leaf,fold,n in zip(leaves,folds,totals))
        summary.append(dict(ed=ed,n=int(counts.sum()),types=int((counts.sum(0)>0).sum()),
                            alpha1=alpha[0],alpha2=alpha[1],alpha3=alpha[2],cv_bits=check))
        np.savez_compressed(HERE/(ed+".npz"),words=np.array(w),prob=p)
        print(summary[-1])
    write("grid.tsv",grid)
    write("folds.tsv",splits)
    write("summary.tsv",summary)

if __name__=="__main__":
    main()
