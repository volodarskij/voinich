#!/usr/bin/env python3
"""Align IVTFF P0 lines within pages, then require exactly equal paragraph spans."""
import csv
import hashlib
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(PROJECT / "analysis/reverse"))
import corpus
import iv  # loaded via corpus

SCALE = 1_000_000
BASE = 350_000
STRONG = 600_000
MARGIN = 100_000


def load(ed):
    """Segment P0 separately in each edition. IDs are only used for checks and output."""
    pages = corpus.pages(ed)
    raw = iter(r for r in iv.read(ed) if r.kind == "P0")
    for p in pages:
        spans = []
        lines = p["lines"]
        for j, line in enumerate(lines):
            r = next(raw)
            assert r.p == p["id"] and r.name == line["id"] and r.words == line["words"]
            if j == 0 or line["head"] or lines[j - 1]["end"]:
                spans.append([])
            spans[-1].append(j)
            line["para"] = len(spans)
            text = re.sub(r"<[^>]*>|\[[^\]]*\]", "", r.raw)
            line["letters"] = re.sub(f"[^{corpus.ABC}]", "", text)
            line["certain"] = "".join(line["words"])
        p["spans"] = spans
    assert next(raw, None) is None
    assert sum(len(p["spans"]) for p in pages) == {"ZL": 701, "IT": 710}[ed]
    return {p["id"]: p for p in pages}


def distances(a):
    """Myers bit-vector Levenshtein, Python integers with unbounded sign extension."""
    if not a:
        return len
    top = 1 << (len(a) - 1)
    masks = {}
    for j, char in enumerate(a):
        masks[char] = masks.get(char, 0) | (1 << j)

    def distance(b):
        d = len(a)
        pos, neg = -1, 0
        for c in b:
            eq = masks.get(c, 0)
            vert = eq | neg
            horiz = (((eq & pos) + pos) ^ pos) | eq
            up, down = neg | ~(horiz | pos), pos & horiz
            d += bool(up & top) - bool(down & top)
            up, down = (up << 1) | 1, down << 1
            pos, neg = down | ~(vert | up), up & vert
        return d

    return distance


def matrix(x, y):
    out = []
    for a in x:
        distance = distances(a)
        row = []
        for b in y:
            length = max(len(a), len(b))
            score = ((length - distance(b)) * SCALE + length // 2) // length if length else 0
            row.append(score)
        out.append(row)
    return out


def prefixes(sim):
    """Maximum alignment score and number of paths attaining it for every prefix."""
    m = len(sim[0])
    table = [[(0, 1)] * (m + 1)]
    for i, row in enumerate(sim):
        prev = table[i]
        cur = [(0, 1)]
        for j, s in enumerate(row):
            candidates = [prev[j + 1], cur[j]]
            if s > BASE:
                score, count = prev[j]
                candidates.append((score + s - BASE, count))
            best = max(candidates)[0]
            cur.append((best, sum(c for v, c in candidates if v == best)))
        table.append(cur)
    return table


def align(sim):
    """Keep only forced edges, even when some other part of the path is ambiguous."""
    forward = prefixes(sim)
    backward = prefixes([row[::-1] for row in sim[::-1]])
    best, total = forward[-1][-1]
    forced = {}
    optional = []
    for i, row in enumerate(sim):
        for j, s in enumerate(row):
            if s <= BASE:
                continue
            left, nleft = forward[i][j]
            right, nright = backward[-2-i][-2-j]
            if left + s - BASE + right == best:
                if nleft * nright == total:
                    assert i not in forced
                    forced[i] = j
                else:
                    optional.append((i, j))
    assert list(forced.values()) == sorted(set(forced.values()))
    return forced, optional


def self_test():
    """Compare the fast edit distance with the ordinary recurrence, and test ties."""
    rng = random.Random(1)
    for _ in range(160):
        a, b = ("".join(rng.choices("abcd", k=rng.randrange(105))) for _ in range(2))
        prev = list(range(len(b) + 1))
        for i, c in enumerate(a, 1):
            cur = [i]
            for j, d in enumerate(b):
                cur.append(min(prev[j] + (c != d), cur[-1] + 1, prev[j + 1] + 1))
            prev = cur
        assert distances(a)(b) == distances(b)(a) == prev[-1]
    assert align(matrix(["aaa", "aaa", "bbb"], ["aaa", "bbb"])) == (
        {2: 1}, [(0, 0), (1, 0)])
    assert align(matrix(["aaa", "bbb", "ccc"], ["aaa", "ccc"])) == (
        {0: 0, 2: 1}, [])
    assert align([[BASE]]) == ({}, [])


def fmt(value):
    return f"{value / SCALE:.6f}"


def write(name, rows):
    with (HERE / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def match(zl, it):
    assert zl.keys() == it.keys()
    pairs, lines, excluded = [], [], []
    counts = Counter()
    for pid in zl:
        zp, ip = zl[pid], it[pid]
        xx, yy = zp["lines"], ip["lines"]
        sim = matrix([r["letters"] for r in xx], [r["letters"] for r in yy])
        forced, optional = align(sim)
        second, alt = align(matrix([r["certain"] for r in xx], [r["certain"] for r in yy]))
        counts["matched"] += len(forced)
        counts["optional_edges"] += len(optional)
        counts["second_matched"] += len(second)
        counts["second_optional_edges"] += len(alt)
        counts["second_confirmed"] += sum(second.get(i) == j for i, j in forced.items())
        counts["different_ids"] += sum(xx[i]["id"] != yy[j]["id"] for i, j in forced.items())
        margins = {}
        for i, j in forced.items():
            row, s = sim[i], sim[i][j]
            next_it = max((v for k, v in enumerate(row) if k != j), default=0)
            next_zl = max((v[j] for k, v in enumerate(sim) if k != i), default=0)
            margins[i] = s - max(next_it, next_zl)
        strict = {i: int(second.get(i) == j and sim[i][j] >= STRONG and margins[i] >= MARGIN)
                  for i, j in forced.items()}
        # Identify paragraph boundaries ONLY now, after both alignments are fixed.
        zmatch, imatch = {}, {}
        for z, indices in enumerate(zp["spans"], 1):
            mapped = [forced.get(i) for i in indices]
            if None in mapped:
                continue
            t = yy[mapped[0]]["para"]
            if mapped != ip["spans"][t - 1]:
                continue
            assert t not in imatch
            zmatch[z], imatch[t] = t, z
            pairs.append(dict(page=pid, zl=z, it=t, strict=min(strict[i] for i in indices),
                              n_lines=len(indices), min_similarity=fmt(min(sim[i][forced[i]] for i in indices)),
                              min_margin=fmt(min(margins[i] for i in indices)),
                              second_ok=int(all(second.get(i) == forced[i] for i in indices))))
        assert list(zmatch.values()) == sorted(imatch)

        inverse = {j: i for i, j in forced.items()}
        for ed, page, other, link, used in (("ZL", zp, yy, forced, zmatch),
                                             ("IT", ip, xx, inverse, imatch)):
            for idx, indices in enumerate(page["spans"], 1):
                if idx not in used:
                    intersects = sorted({other[link[i]]["para"] for i in indices if i in link})
                    excluded.append(dict(page=pid, edition=ed, para=idx, n_lines=len(indices),
                                         missing_lines=sum(i not in link for i in indices),
                                         other_paras=",".join(map(str, intersects))))
        # Emit forced and unmatched endpoints. An ambiguous line is kept unmatched.
        for i, x in enumerate(xx):
            j = forced.get(i)
            y = yy[j] if j is not None else None
            lines.append(dict(page=pid, zl_id=x["id"], it_id=y["id"] if y else "",
                              zl=x["para"], it=y["para"] if y else "",
                              similarity=fmt(sim[i][j]) if y else "",
                              margin=fmt(margins[i]) if y else "",
                              second_it_id=yy[second[i]]["id"] if i in second else "",
                              strict_line=strict.get(i, 0), paired=int(x["para"] in zmatch)))
        for j, y in enumerate(yy):
            if j not in inverse:
                lines.append(dict(page=pid, zl_id="", it_id=y["id"], zl="", it=y["para"],
                                  similarity="", margin="", second_it_id="", strict_line=0, paired=0))
    for k, ed, n in (("zl", "ZL", 701), ("it", "IT", 710)):
        assert len({(r["page"], r[k]) for r in pairs}) == len(pairs)
        assert len(pairs) + sum(r["edition"] == ed for r in excluded) == n
    assert sum(r["paired"] for r in lines) == sum(r["n_lines"] for r in pairs)
    return pairs, lines, excluded, counts


def main():
    if not __debug__:
        raise RuntimeError("Run without -O so validation checks remain enabled.")
    self_test()
    zl, it = load("ZL"), load("IT")
    pairs, lines, excluded, counts = match(zl, it)
    # Dataset-specific check, after textual matching. Never feed ID matches into align().
    def by_id(pages):
        return {tuple(p["lines"][i]["id"] for i in indices): (pid, k)
                for pid, p in pages.items() for k, indices in enumerate(p["spans"], 1)}
    zh, ih = by_id(zl), by_id(it)
    assert len(zh) == 701 and len(ih) == 710
    ref = {(zh[key][0], zh[key][1], ih[key][1]) for key in zh.keys() & ih.keys()}
    assert ref == {(r["page"], r["zl"], r["it"]) for r in pairs}
    assert [r["zl_id"] for r in lines if r["it_id"] != r["zl_id"]] == ["f106r.29"]
    assert sum(r["strict"] for r in pairs) == 660 and len(pairs) == 664
    for name, records in (("pairs.tsv", pairs), ("lines.tsv", lines), ("excluded.tsv", excluded)):
        write(name, records)
    print(dict(counts))
    for sample in (pairs, [r for r in pairs if r["strict"]]):
        print(len(sample), "pairs on", len({r["page"] for r in sample}), "pages,",
              sum(r["n_lines"] for r in sample), "lines")
    sources = [Path(corpus.__file__), Path(iv.__file__), *iv.FILES.values()]
    local = [HERE / name for name in ("PLAN.md", "match.py", "pairs.tsv", "lines.tsv", "excluded.tsv", "README.md")]
    paths = sources + local
    (HERE / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(PROJECT)}\n" for p in paths),
        encoding="utf-8")


if __name__ == "__main__":
    main()
