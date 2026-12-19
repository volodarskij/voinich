#!/usr/bin/env python3
"""Check published quire orders on P0 boundaries. Python 3.10+, standard library."""
import csv
import hashlib
import itertools as it
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = {"ZL": HERE.parents[2] / "data/ZL3b-n.txt", "IT": HERE.parent / "IT2a-n.txt"}
# Layfield & Davis, doi:10.4000/16k0a, tables 14 and 15.
# Left folio numbers identify physical bifolia. Each one is read a-r, a-v, b-r, b-v.
ORDERS = {
    13: {"T14": (77, 78, 75, 76, 79), "T15": (76, 77, 79, 75, 78)},
    20: {"T14": (105, 104, 106, 107, 108, 103)},
}
PARTNERS = {13: dict(zip(range(75, 80), range(84, 79, -1))),
            20: dict(zip(range(103, 109), range(116, 110, -1)))}
LOCUS = re.compile(r'^<f(\d+[rv])\.(\d+),.P0>\s*(.*)')
PAGE = re.compile(r'^<f(\d+[rv])>.*?\$Q=(\w).*?\$B=(\d+)')

def read(path):
    pages, leaves = defaultdict(list), {}
    text = re.sub(r'/\s*\n/', '', path.read_text(encoding="utf-8"))
    for line in text.splitlines():
        if m := LOCUS.fullmatch(line):
            p, number, s = m.groups()
            pages[p].append((int(number), s))
        if m := PAGE.match(line):
            p, q, b = m.groups()
            leaves[p] = (q, b)
    for q, pairs in PARTNERS.items():
        for a,b in pairs.items():
            assert leaves[f'{a}r'] == leaves[f'{a}v'] == leaves[f'{b}r']
            for p in (f'{a}r', f'{a}v', f'{b}r', f'{b}v'):
                if p != "116v":
                    assert len(pages[p]) >= 2 and leaves[p] == leaves[f'{a}r']
    assert not pages.get("116v")
    return pages

def words(lines, split=False):
    """Use only fully legible lower-case EVA strings. Discard uncertain groups by default."""
    seen = set()
    for _, s in lines:
        s = re.sub(r'<![^>]*>|<[%$]>|[{}]', '', s)
        s = re.sub(r'<[-~]>', '.', s)
        if split:
            s = s.replace(',', '.')
        seen.update(x for x in s.split('.') if re.fullmatch('[a-z]+', x))
    return seen

def cosine(a, b, weight):
    # Binary overlap. Sorted sums keep arithmetic independent of the hash seed.
    def mass(xs):
        return math.fsum(weight[x]**2 for x in sorted(xs))
    return mass(a & b) / math.sqrt(mass(a) * mass(b))

def summarize(distribution, observed):
    eq = sum(abs(x-observed) <= 1e-12 for x in distribution)
    gt = sum(x > observed + 1e-12 for x in distribution)
    return dict(observed=observed, mean=statistics.mean(distribution),
                n=len(distribution), above=gt, tied=eq, at_least=gt+eq,
                fraction=(gt+eq)/len(distribution))

def write(filename, rows):
    with (HERE / filename).open("w", encoding="utf-8", newline="") as output:
        w = csv.DictWriter(output, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k:f"{v:.10f}" if isinstance(v,float) else v for k,v in row.items()})

def run():
    summary, edges, permutations, checks, inputs = [], [], [], [], []
    for source, path in SOURCES.items():
        pages = read(path)
        inputs.append(dict(source=source, filename=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        for q,pairs in PARTNERS.items():
            folios = sorted([*pairs,*pairs.values()])
            for variant in ["strict", "idf", "split"]:
                info = dict(source=source, quire=q, variant=variant)
                split = variant == "split"
                texts = {p:pages[p] for f in folios for p in (f'{f}r',f'{f}v') if pages.get(p)}
                docs = [words(lines, split) for lines in texts.values()]
                df = Counter(w for doc in docs for w in doc)
                weight = {w: 1 + math.log((1+len(docs))/(1+n)) if variant == "idf" else 1 for w,n in df.items()}
                score = {}
                for a,c in it.permutations(pairs,2):
                    left, right = f'{pairs[a]}v', f'{c}r'
                    if left == '116v':
                        continue
                    tail, head = pages[left][-2:], pages[right][:2]
                    u, v = words(tail, split), words(head, split)
                    score[a,c] = cosine(u,v,weight)
                    edges.append(dict(**info, left=left, right=right,
                            loci_left=' '.join(str(x[0]) for x in tail), loci_right=' '.join(str(x[0]) for x in head),
                            unique_left=len(u), unique_right=len(v), shared=' '.join(sorted(u&v)),
                            similarity=score[a,c]))
                qualified = {}
                for order in it.permutations(pairs):
                    values = [score[e] for e in it.pairwise(order) if e in score]
                    valid = len(values) == len(order)-1
                    assert valid == (q == 13 or order[-1] == 103)
                    average = statistics.mean(values)
                    if valid:
                        qualified[order] = average
                    if variant == "strict":
                        permutations.append(dict(**info, order=' '.join(map(str,order)), joins=len(values),
                                                 comparable=valid, observed_mean=average))
                assert len(qualified) == 120
                for candidate, order in ORDERS[q].items():
                    full = list(qualified.values())
                    same_first = [x for permutation,x in qualified.items() if permutation[0] == order[0]]
                    for condition,dist in [("primary",full),("fixed_first",same_first)]:
                        assert len(dist) == (120 if condition=="primary" else 24)
                        summary.append(dict(**info,candidate=candidate,condition=condition,
                                            **summarize(dist,qualified[order])))
                if variant == 'strict':
                    # Sensitivity of the same two-line statistic to local proximity:
                    # compare 1-2 versus 3-4 on each starting recto with all pairings.
                    local = {(a,b):cosine(words(pages[f'{a}r'][:2]),words(pages[f'{b}r'][2:4]),weight)
                             for a,b in it.product(pairs,repeat=2)}
                    def measure(assignment):
                        return statistics.mean(local[a,b] for a,b in zip(pairs,assignment))
                    dist = [measure(x) for x in it.permutations(pairs)]
                    checks.append(dict(**info, **summarize(dist,measure(pairs))))
    write('sources.tsv', inputs)
    write('summary.tsv', summary)
    write('joins.tsv', edges)
    write('orders.tsv', permutations)
    write('proximity.tsv', checks)

if __name__ == "__main__":
    run()
