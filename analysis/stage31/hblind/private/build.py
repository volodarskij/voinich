"""Reproduce the sealed test using the adjacent plan and seed. Standard Python 3."""
import collections
import csv
import hashlib
import hmac
import json
from pathlib import Path
import random
import re
import resource
import string
import sys
import time
import unicodedata

START, CPU = time.perf_counter(), time.process_time()
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
PLAN = json.loads((ROOT / "plan.json").read_text())
P, Q, K = [PLAN[k] for k in ("open", "hidden", "words")]
N, ABC = P+Q, string.ascii_lowercase
SEED = bytes.fromhex((ROOT / "seed.txt").read_text())
SRC = dict(la="historical", de="german", en="english")


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rng(tag):
    return random.Random(hmac.digest(SEED, tag.encode("ascii"), "sha256"))


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"))+"\n", encoding="utf-8")


def words(s):
    s = s.casefold().replace("æ", "ae").replace("œ", "oe")
    s = unicodedata.normalize("NFD", s)
    return re.findall("[a-z]+", "".join(c for c in s if not unicodedata.combining(c)))


def corpus(lang):
    folder = BASE / SRC[lang]
    rows = json.loads((folder / "articles.json").read_text(encoding="utf-8"))
    labels = {row["id"]: row["label"] for row in rows}
    assert len(labels) == len(rows)
    if lang == "en":
        with (folder / "links.tsv").open(encoding="utf-8") as file:
            links = [row for row in csv.DictReader(file, delimiter="\t")
                     if row["single"] and re.fullmatch("[0-9]+", row["ref"])]
        labels = {row["ref"]: row["single"] for row in links}
        assert len(labels) == len(links)
    counts = collections.Counter(tuple(words(label)) for label in labels.values())
    data = {}
    for row in rows:
        k = row["id"]
        title = words(labels.get(k, ""))
        body = words(row["text"])
        if len(title) == 1 and counts[tuple(title)] == 1 and len(body) >= K:
            data[k] = (title[0], body[:K])
    refs = list(data)
    rng(f"split/{lang}").shuffle(refs)
    n = round(len(refs)*PLAN["reserved_fraction"])
    split = [refs[n:], refs[:n]]
    assert len(split[0]) >= 2*P and len(split[1]) >= 2*Q
    freq = collections.Counter(c for k in split[0] for w in data[k][1] for c in w)
    return data, split, sorted(ABC, key=lambda c: -freq[c])


def book(mode, order, r):
    alpha = r.sample(ABC, len(ABC))
    nulls = []
    if mode == "homophones":
        pairs = [x+y for x in alpha[18:] for y in ABC]
        codes = alpha[:18] + r.sample(pairs, 34)
        table = {c: [codes[i], codes[i+26]] for i,c in enumerate(order)}
    elif mode == "digraphs":
        # Disjoint matchings. Every symbol has degree two on either side.
        beta = r.sample(ABC, 26)
        offset = r.randrange(1, 26)
        codes = [x+beta[(i+j)%26] for j in (0, offset) for i,x in enumerate(alpha)]
        r.shuffle(codes)
        table = {c: codes[2*i:2*i+2] for i,c in enumerate(order)}
    elif mode == "suffix_noise":
        # Reversed prefix construction. Two additional codes convey no letter.
        pairs = [x+y for y in alpha[14:] for x in ABC]
        rest = r.sample(pairs, 60)
        nulls, rest = rest[:2], rest[2:]
        table = {c: [alpha[i] if i < 14 else rest.pop()] for i,c in enumerate(order)}
        for i,c in enumerate(order):
            table[c].extend(rest.pop() for _ in range(1+(i<14)+(i<6)))
        assert not rest
    else:
        raise ValueError(mode)
    reverse = mode == "suffix_noise"
    codes = [w for seq in table.values() for w in seq] + nulls
    if reverse:
        codes = [w[::-1] for w in codes]
    assert len(set(codes)) == len(codes)
    assert not any(w.startswith(v) for w in codes for v in codes if w != v)
    return table, nulls


def render(mode, order, labels, articles, i):
    table, nulls = book(mode, order, rng(f"book/{i}"))
    r = rng(f"coins/{i}")
    def enc(word):
        result = []
        for c in word:
            result.append(r.choice(table[c]))
            if nulls and r.random() < 0.15:
                result.append(r.choice(nulls))
        return "".join(result)
    return [enc(w) for w in labels], [[enc(w) for w in row] for row in articles], table, nulls


def mosaic(donors, r):
    # Each entire column is conserved, as are short runs within columns.
    grid = [[] for _ in donors]
    j, trace = 0, []
    while j < K:
        step = r.choice([s for s in range(3,10) if j+s == K or j+s <= K-3])
        perm = r.sample(range(len(donors)), len(donors))
        trace.append([j, j+step, perm])
        for a,b in enumerate(perm):
            grid[a].extend(donors[b][j:j+step])
        j += step
    return grid, trace


def trial(i, lang, mode, condition, source):
    data, split, order = source
    take = rng(f"sample/{i}")
    labels, donors, rows, traces = [], [], [], []
    paired = condition == "paired"
    for ids,n in zip(split, (P,Q)):
        draw = take.sample(ids, n if paired else 2*n)
        labels.extend(draw[:n])
        bodies = draw[:n] if paired else draw[n:]
        donors.extend(bodies)
        group = [data[k][1] for k in bodies]
        if condition == "mosaic":
            group, trace = mosaic(group, rng(f"blocks/{i}/{n}"))
            traces.append(trace)
        rows.extend(group)
    assert paired or set(labels).isdisjoint(donors)
    titles = [data[k][0] for k in labels]
    names, coded, table, nulls = render(mode, order, titles, rows, i)
    shuffle = rng(f"shuffle/{i}").sample(range(Q), Q)
    body = coded[:P] + [coded[P+j] for j in shuffle]
    answer = [shuffle.index(j) for j in range(Q)] if paired else None
    assert len(set(names)) == len(set(map(tuple,body))) == N
    assert all(len(row) == K for row in body)
    assert all(re.fullmatch("[a-z]+", w) for row in [names,*body] for w in row)
    entry = dict(id=i, labels=names, articles=body)
    key = dict(id=i, family=mode, language=lang, condition=condition, answer=answer)
    log = dict(id=i, labels=labels, donors=donors, mosaic=traces, shuffle=shuffle,
               table=table, nulls=nulls)
    return entry, key, log


def main():
    assert digest(ROOT/"seed.txt") == PLAN["seed_sha256"]
    assert all(digest(BASE/p) == h for p,h in PLAN["source_sha256"].items())
    sources = {lang:corpus(lang) for lang in PLAN["languages"]}
    design = [(lang,mode,cond) for lang in sources
              for mode,counts in PLAN["conditions_per_language"].items()
              for cond,n in counts.items() for _ in range(n)]
    rng("order").shuffle(design)
    entries, keys, logs = [], [], []
    times = collections.Counter()
    for i,(lang,mode,cond) in enumerate(design,1):
        start = time.perf_counter()
        entry, key, log = trial(i, lang, mode, cond, sources[lang])
        entries.append(entry)
        keys.append(key)
        logs.append(log)
        times[mode] += time.perf_counter()-start
    assert len(entries)==60
    dump(ROOT/"key.json", keys)
    dump(ROOT/"audit.json", dict(splits={k:v[1] for k,v in sources.items()}, trials=logs))
    dump(ROOT/"trials.tmp", entries)
    release = ROOT.parent/"trials.json"
    (ROOT/"trials.tmp").replace(release)
    costs = dict(python=sys.version.split()[0], trials=len(entries), title_tokens=N*len(entries),
                 body_tokens=N*K*len(entries), bytes=release.stat().st_size,
                 wall_seconds_by_family=times, wall_seconds=time.perf_counter()-START,
                 cpu_seconds=time.process_time()-CPU,
                 maxrss_KiB_linux=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                 paid_api_calls_in_generator=0)
    if not (ROOT/"costs.json").exists():
        dump(ROOT/"costs.json", costs)


if __name__ == "__main__":
    main()
