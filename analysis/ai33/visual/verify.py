"""Audit saved ranks without torch. Optional independent all-words geometry audit."""
import argparse
import csv
import hashlib
import itertools
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def table(name):
    with (HERE / name).open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def audit(rows):
    """Check all panels on each image, including surrounding text and shared scans."""
    from PIL import Image
    path = ROOT / "analysis/stage30"
    data = path / "refs/explorer.zip"
    dim = {}
    for scan in sorted({v["scan"] for v in rows}):
        with Image.open(path / "photos" / (scan + ".jpg")) as f:
            dim[scan] = f.size
    found = missing = 0
    checked = set()
    with zipfile.ZipFile(data) as arc:
        for name in sorted(arc.namelist()):
            if "/folio/" not in name or not name.endswith(".json"):
                continue
            panel = json.loads(arc.read(name))
            scan = (panel["service"] or "").split("/")[-1]
            if scan not in dim:
                continue
            checked.add(scan)
            width, height = dim[scan]
            sx, sy = width / panel["width"], height / panel["height"]
            for w in panel["words"]:
                if not w[2]:
                    missing += 1
                    continue
                found += 1
                x, y, u, v = w[2]
                for r in rows:
                    if r["scan"] != scan:
                        continue
                    a, b, c, d = (int(r[k]) for k in ("x0", "y0", "x1", "y1"))
                    assert max(a-u*sx, b-v*sy, x*sx-c, y*sy-d) >= 3, (r["locus"], w[0])
    assert checked == set(dim) and (found, missing) == (2474, 16)
    print("Archive sha256", hashlib.sha256(data.read_bytes()).hexdigest())
    print("Word boxes on all", len(checked), "scans:", found, "clear,", missing, "missing")


def check(rows):
    outputs = defaultdict(dict)
    for r in table("predictions.tsv"):
        key = r["book"], r["model"]
        pair = r["image"], r["text"]
        assert pair not in outputs[key]
        outputs[key][pair] = float(r["cosine"])
    data = json.loads((HERE / "results.json").read_text())
    assert len(rows) == len({r["locus"] for r in rows}) == 122
    assert {r["scan"] for r in rows if r["q"] == "O"}.isdisjoint(r["scan"] for r in rows if r["q"] == "S")
    groups = defaultdict(list)
    for row in rows:
        assert float(row["clearance"]) >= 3
        if row["q"] == "S":
            groups[row["panel"], row["row"], row["kind"]].append(row["locus"])
    assert len(groups) == 18 and sum(map(len, groups.values())) == 77
    assert set(outputs) == {(b, k) for b in data for k in data[b]["models"]}
    for (book, key), scores in outputs.items():
        stats = data[book]["models"][key]
        assert set(scores) == {pair for ids in groups.values() for pair in itertools.product(ids, repeat=2)}
        assert all(abs(s) <= 1 for s in scores.values())
        both = []
        for reverse, direction in enumerate(["image_to_text", "text_to_image"]):
            ranks, tops = [], []
            for locs in groups.values():
                rg, tg = [], []
                for i in locs:
                    ref = scores[i, i]
                    other = [scores[j, i] if reverse else scores[i, j] for j in locs if j != i]
                    rg.append(mean((ref > t) + 0.5*(ref == t) for t in other))
                    tg.append(int(ref >= max(other))/(1 + other.count(ref)))
                ranks.append(mean(rg))
                tops.append(mean(tg))
            assert abs(mean(ranks) - stats["rank_"+direction]) < 1e-12
            assert abs(mean(tops) - stats["top1_"+direction]) < 1e-12
            both.append(mean(ranks))
        assert abs(mean(both) - stats["rank"]) < 1e-12
    print(len(outputs), "saved model/transcription tables,", sum(map(len, outputs.values())), "scores: ranks OK")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--boxes", action="store_true")
    args = p.parse_args()
    rows = table("measurements.tsv")
    check(rows)
    if args.boxes:
        audit(rows)
