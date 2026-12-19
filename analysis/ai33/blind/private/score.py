"""Score a fixed set of TSV predictions. No generator or reader imports."""
from collections import Counter
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
from statistics import mean

HERE = Path(__file__).resolve().parent
CLASSES = ["mono", "homo", "chunk", "copy", "local"]
HEADER = ["id", *CLASSES, "reject"]
MESSAGE = set(CLASSES[:3])


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(cond, msg):
    if not cond:
        raise ValueError(msg)


def verify():
    raw = (HERE / "key.json").read_bytes()
    key = json.loads(raw)
    books = (HERE.parent / "public/books.jsonl").read_bytes()
    sums = f"{digest(raw)}  key.json\n{digest(books)}  ../public/books.jsonl\n"
    check(sums.encode() == (HERE / "SHA256SUMS").read_bytes(), "invalid SHA256SUMS")
    check(digest(books) == key["books_sha256"], "unexpected sample file")
    for f, h in key["files"].items():
        check(digest((HERE / f).read_bytes()) == h, f"{f} changed")
    ids = set()
    for line in books.splitlines():
        obj = json.loads(line)
        check(set(obj) == {"id", "pages"} and obj["id"] not in ids, "invalid book id/schema")
        ids.add(obj["id"])
        pages = obj["pages"]
        check(len(pages) == 16 and all(len(p) == 12 for p in pages), "invalid layout")
        check(all(re.fullmatch(r"[a-z]+( [a-z]+){7}", s) for p in pages for s in p),
              "invalid tokens")
    check(ids == key["answers"].keys(), "missing or unknown key")
    check(Counter(a["family"] for a in key["answers"].values())
          == {c: 30 for c in [*CLASSES, "other"]}, "unexpected balance")
    check(len({a["plain_sha256"] for a in key["answers"].values()}) == len(ids),
          "repeated original sequence")
    for src, meta in key["sources"].items():
        rows = [a for a in key["answers"].values() if a["source"] == src]
        starts = sorted(a["start"] for a in rows)
        check(0 <= starts[0] and starts[-1] + 1536 <= meta["size"]
              and all(y - x >= 1536 for x, y in zip(starts, starts[1:])), "overlap")
        check(len(set(Counter(a["family"] for a in rows).values())) == 1, "source imbalance")
    return digest(raw), key["answers"]


def read_predictions(raw, ids):
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig")), delimiter="\t")
    check(next(reader, None) == HEADER, "expected TSV header " + repr(HEADER))
    result = {}
    for n, row in enumerate(reader, 2):
        check(len(row) == len(HEADER), f"invalid row {n}")
        uid, *values, reject = row
        check(uid in ids and uid not in result, f"invalid or duplicate ID at row {n}")
        probs = list(map(float, values))
        total = math.fsum(probs)
        check(all(0 <= x <= 1 and math.isfinite(x) for x in probs)
              and abs(total - 1) <= 1e-5, f"invalid probabilities at row {n}")
        check(reject in ("0", "1"), f"invalid reject at row {n}")
        result[uid] = ([x / total for x in probs], bool(int(reject)))
    check(result.keys() == ids, "incomplete predictions")
    return result


def avg(xs):
    xs = list(xs)
    return mean(xs) if xs else None


def stats(rows):
    known = [r for r in rows if r["family"] != "other"]
    kept = [r for r in known if not r["reject"]]
    null = [r for r in known if r["family"] not in MESSAGE]
    sig = [r for r in known if r["family"] in MESSAGE]
    result = dict(n=len(rows), rejected=sum(r["reject"] for r in rows),
                  mean_max_p=avg(r["max_p"] for r in rows))
    if known:
        result.update(
            closed_n=len(known), accuracy=avg(r["credit"] for r in known),
            accepted=len(kept), accepted_accuracy=avg(r["credit"] for r in kept),
            accepted_correct=sum(r["credit"] for r in kept),
            mean_gain_bits=avg(r["gain_bits"] for r in known),
            sum_gain_bits=sum(r["gain_bits"] for r in known),
            zeros=sum(r["p_true"] == 0 for r in known),
            brier=avg(r["brier"] for r in known),
            no_message_n=len(null), false_message=sum(r["claims_message"] for r in null),
            message_n=len(sig), true_message=sum(r["claims_message"] for r in sig),
            no_message_accepted=sum(not r["reject"] for r in null),
            message_accepted=sum(not r["reject"] for r in sig),
            false_message_argmax=sum(r["top_message"] for r in null),
            true_message_argmax=sum(r["top_message"] for r in sig))
    return result


def evaluate(answers, preds):
    rows = []
    for uid, a in sorted(answers.items()):
        p, reject = preds[uid]
        family = a["family"]
        tops = [c for c, x in zip(CLASSES, p) if x == max(p)]
        row = dict(id=uid, family=family, mode=a["mode"], source=a["source"], reject=reject,
                   top=tops, max_p=max(p), p_message=math.fsum(p[:3]))
        if family in CLASSES:
            y = p[CLASSES.index(family)]
            row.update(p_true=y, credit=int(family in tops) / len(tops),
                       gain_bits=math.log2(5 * max(y, 1e-12)),
                       brier=sum((v - int(c == family))**2 for c, v in zip(CLASSES, p)),
                       claims_message=not reject and row["p_message"] > .5,
                       top_message=0 if reject else len(MESSAGE.intersection(tops)) / len(tops))
        rows.append(row)
    closed = [r for r in rows if r["family"] in CLASSES]
    novelty = [r for r in rows if r["family"] == "other"]
    groups = {}
    for f in ("family", "mode", "source"):
        groups[f] = {k: stats([r for r in rows if r[f] == k]) for k in sorted({r[f] for r in rows})}
    return dict(closed=stats(closed), other=stats(novelty), by=groups, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--sha256", help="expected SHA256 of predictions")
    args = parser.parse_args()
    raw = args.predictions.read_bytes()
    if args.sha256:
        check(args.sha256 == digest(raw), "predictions changed")
    sha, answers = verify()
    result = evaluate(answers, read_predictions(raw, answers.keys()))
    result.update(key_sha256=sha, predictions_sha256=digest(raw))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
