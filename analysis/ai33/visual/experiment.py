"""Small symmetric contrastive retrieval trial on labeled plants, train O, test S."""
import csv
import json
from itertools import product
from pathlib import Path
from collections import defaultdict, Counter

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
MODELS = ("EVA", "layout", "both")
N = 9999
SEEDS = range(3301, 3306)


def groups(rows, q, keep=None):
    """Same image class in the same row of the same panel."""
    by = defaultdict(list)
    for i, v in enumerate(rows):
        if v["q"] == q and (keep is None or keep(v)):
            by[v["panel"], v["row"], v["kind"]].append(i)
    return [sorted(ids, key=lambda i: float(rows[i]["rank"])) for ids in by.values() if len(ids) >= 2]


def ngrams(words, n):
    def features(s):
        w = "^" + s + "$"
        return {w[i:i+k] for k in (1, 2, 3) for i in range(len(w)-k+1)}

    seen = list(map(features, words))
    vocab = sorted(set.union(*seen[:n]))
    x = torch.tensor([[int(t in s) for t in vocab] for s in seen], dtype=torch.float64)
    return F.normalize(x)


def standardize(raw, n):
    x = torch.tensor(raw, dtype=torch.float64)
    return (x - x[:n].mean(0)) / x[:n].std(0, correction=0).clamp_min(1e-10)


def inputs(rows, n, book):
    words = [v[book] for v in rows]
    assert all(words)
    image = [[float(v[f"v{k}"]) for k in range(45)] for v in rows]
    layout = [[len(v[book])] + [float(v[k]) for k in ("width", "height", "rank", "dy")] for v in rows]
    eva = ngrams(words, n)
    geo = F.normalize(standardize(layout, n))
    texts = dict(EVA=eva, layout=geo, both=torch.cat((eva, geo), dim=1))
    if book == "ZL":
        y = np.array(image)[:, :3]
        bits = y > np.median(y[:n], axis=0)
        code = ["".join(pair[int(b)] for pair, b in zip(("ab", "cd", "ef"), row)) for row in bits]
        texts.update(code=ngrams(code, n), empty=ngrams(["x"]*len(rows), n))
    return standardize(image, n), texts


def fit(train, vision, caption, n, seed):
    torch.manual_seed(seed)
    left = nn.Linear(vision.shape[1], 8, bias=False, dtype=torch.float64)
    right = nn.Linear(caption.shape[1], 8, bias=False, dtype=torch.float64)
    optimizer = torch.optim.AdamW([left.weight, right.weight], lr=0.01, weight_decay=0.1)
    # Block diagonal mask: other panels, rows and classes never supply easy negatives.
    allowed = torch.zeros((n, n), dtype=torch.bool)
    weights = torch.zeros(n, dtype=torch.float64)
    target = torch.arange(n)
    for group in train:
        ix = torch.tensor(group)
        allowed[ix[:, None], ix[None, :]] = True
        weights[ix] = 1 / (len(group)*len(train))
    assert allowed.diagonal().all() and abs(weights.sum().item()-1) < 1e-10

    def scores(x, y):
        return F.normalize(left(x)) @ F.normalize(right(y)).T

    for _ in range(60):
        optimizer.zero_grad()
        logits = (scores(vision[:n], caption[:n]) / 0.2).masked_fill(~allowed, -torch.inf)
        loss = sum(F.cross_entropy(t, target, reduction="none") @ weights
                   for t in (logits, logits.T)) / 2
        loss.backward()
        optimizer.step()
    with torch.no_grad():
        return scores(vision, caption).numpy()


def cells(scores):
    """At each cell (image i, text j), its rank and top-1 credit if it were the true link."""
    def rows(m):
        diff = m[:, :, None] - m[:, None, :]
        ahead = ((diff > 0).sum(2) + .5*((diff == 0).sum(2)-1)) / (len(m)-1)
        best = (m == m.max(1, keepdims=True))
        return ahead, best / best.sum(1, keepdims=True)

    it, top_it = rows(scores)
    ti, top_ti = rows(scores.T)
    return np.stack([(it+ti.T)/2, it, ti.T, top_it, top_ti.T], axis=-1)


def metrics(score, blocks):
    per_group = []
    for ids in blocks:
        m = cells(score[np.ix_(ids, ids)])
        per_group.append(m[np.arange(len(ids)), np.arange(len(ids))].mean(0))
    return np.mean(per_group, axis=0)


def permutations(rows, blocks):
    rng = np.random.default_rng(33401)
    scans = sorted({rows[ids[0]]["scan"] for ids in blocks})
    flips = np.array(list(product([0, 1], repeat=len(scans))))
    out = []
    for ids in blocks:
        n = len(ids)
        ind = np.arange(n)
        allp = np.vstack((ind, rng.random((N, n)).argsort(axis=1)))
        local = np.tile(ind, (N+1, 1))
        sync = np.tile(ind, (len(flips), 1))
        active = flips[:, scans.index(rows[ids[0]]["scan"])] == 1
        for i in range(0, n-1, 2):
            choose = np.r_[False, rng.integers(2, size=N).astype(bool)]
            local[choose, i:i+2] = [i+1, i]
            sync[active, i:i+2] = [i+1, i]
        out.append((allp, local, sync))
    return out


def null_scores(score, blocks, perm):
    totals = [np.zeros(len(p)) for p in perm[0]]
    for ids, ps in zip(blocks, perm):
        a = cells(score[np.ix_(ids, ids)])[:, :, 0]
        for vals, p in zip(totals, ps):
            vals += a[p, np.arange(len(ids))].mean(axis=1) / len(blocks)
    return totals


def pvalue(null, observed):
    return float((null >= observed-1e-10).mean())


def results(rows, book, output):
    train = groups(rows, "O")
    test = groups(rows, "S")
    n = sum(map(len, train))
    assert sorted(sum(train, [])) == list(range(n))
    assert sorted(sum(test, [])) == list(range(n, len(rows)))
    assert not {r["scan"] for r in rows[:n]} & {r["scan"] for r in rows[n:]}
    v, texts = inputs(rows, n, book)
    perm = permutations(rows, test)
    old = set(r[book] for r in rows[:n])
    duplicates = Counter((r["panel"], r["row"], r["kind"], r[book]) for r in rows[n:])
    unknown = groups(rows, "S", lambda r: r[book] not in old)
    unique = groups(rows, "S", lambda r: duplicates[r["panel"], r["row"], r["kind"], r[book]] == 1)
    root = groups(rows, "S", lambda r: r["kind"] != "L")
    scans = sorted({r["scan"] for r in rows[n:]})
    trial = dict(train=n, test=len(rows)-n, train_groups=len(train), test_groups=len(test),
                 test_scans=len(scans), test_group_sizes=list(map(len, test)),
                 training_scans=len({r["scan"] for r in rows[:n]}),
                 unseen_n=sum(map(len, unknown)), unique_n=sum(map(len, unique)), non_L_n=sum(map(len, root)),
                 chance_top1=float(np.mean([1/len(ids) for ids in test])),
                 vocab=texts["EVA"].shape[1], models={})
    nulls = {}
    for model, x in texts.items():
        ensemble = [fit(train, v, x, n, seed) for seed in SEEDS]
        scores = np.mean(ensemble, axis=0).round(8)
        m = metrics(scores, test)
        random, local, sync = null_scores(scores, test, perm)
        nulls[model] = random
        assert np.allclose([random[0], local[0], sync[0]], m[0])
        if model == "empty":
            assert np.allclose(m, [0.5]*3 + [trial["chance_top1"]]*2)
        stats = dict(train_rank=metrics(scores, train)[0], rank=m[0],
                     rank_image_to_text=m[1], rank_text_to_image=m[2],
                     top1_image_to_text=m[3], top1_text_to_image=m[4],
                     p=pvalue(random, m[0]), p_neighbors=pvalue(local, m[0]), p_scan_swaps=pvalue(sync, m[0]),
                     null_95=np.quantile(random[1:], [0.025, 0.975]).tolist(),
                     unseen=metrics(scores, unknown)[0], unique=metrics(scores, unique)[0],
                     non_L=metrics(scores, root)[0],
                     omit_scan={s: metrics(scores, groups(rows, "S", lambda r: r["scan"]!=s))[0] for s in scans},
                     seeds=[metrics(a.round(8), test)[0] for a in ensemble])
        trial["models"][model] = stats
        for ids in test:
            for i in ids:
                for j in ids:
                    output.writerow([book, model, rows[i]["locus"], rows[j]["locus"], f"{scores[i,j]:.8f}"])
    max_stat = np.maximum.reduce([nulls[key] for key in MODELS])
    for key in MODELS:
        stat = trial["models"][key]
        stat["p_max3"] = pvalue(max_stat, stat["rank"])
    return trial


def main():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with (HERE / "measurements.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    with (HERE / "predictions.tsv").open("w") as f:
        output = csv.writer(f, delimiter="\t", lineterminator="\n")
        output.writerow("book model image text cosine".split())
        summary = {b: results(rows, b, output) for b in ["ZL", "IT"]}
    main = summary["ZL"]["models"]
    for key in ["EVA", "both"]:
        s = main[key]
        s["passes"] = bool(s["rank"] >= .60 and s["p_max3"] <= .05 and s["rank"] > main["layout"]["rank"]
                            and min(s["omit_scan"].values()) > .5 and s["unseen"] > .5
                            and summary["IT"]["models"][key]["rank"] > .5 and s["p_neighbors"] <= .05)
    (HERE / "results.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    for book, data in summary.items():
        print(book, data["train"], data["test"], data["train_groups"], data["test_groups"])
        for key, s in data["models"].items():
            print(key, " ".join(f"{k}={v:.4f}" for k,v in s.items() if isinstance(v, float)))


if __name__ == "__main__":
    main()
