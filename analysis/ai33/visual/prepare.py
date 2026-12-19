"""Recompute the image and text measurements from the frozen stage 30 sources."""
import csv
import hashlib
import sys
from pathlib import Path
from collections import Counter, defaultdict

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1] / "stage30"
sys.path.insert(0, str(STAGE))
from test import samples, g, tab
from iv import read, FILES


def descriptor(rgb):
    """No absolute position or transcription here. Channel range 0..255."""
    lum = rgb.mean(axis=2)
    rg = rgb[:, :, 0] - rgb[:, :, 1]
    gb = rgb[:, :, 1] - rgb[:, :, 2]
    dy, dx = np.gradient(lum)
    return [lum.mean(), rg.mean(), np.hypot(dx, dy).mean(), gb.mean(),
            lum.std(), rg.std(), gb.std(), np.abs(dx).mean(), np.abs(dy).mean()]


def pixels(image, box):
    rgb = np.asarray(image.crop(box), dtype=np.float64)
    tiles = [col for row in np.array_split(rgb, 2) for col in np.array_split(row, 2, axis=1)]
    return [round(float(f), 6) for tile in [rgb] + tiles for f in descriptor(tile)]


def boxes(scan, w, h):
    # Manual centerline plus original height, in addition to the automatic rectangle.
    manual = tab("frames/manual")
    for loc, v in g.items():
        if v.scan != scan or not v.x0:
            continue
        sx, sy = w / int(v.width), h / int(v.height)
        x0, x1 = int(v.x0) * sx, int(v.x1) * sx
        y0, y1 = int(v.y0) * sy, int(v.y1) * sy
        yield loc, (x0, y0, x1, y1)
        if loc in manual:
            r = manual[loc]
            rad = (y1 - y0) / 2
            yield loc + "_manual", (int(r.x0), int(r.yc)-rad, int(r.x1), int(r.yc)+rad)


def gap(a, b):
    # Maximum signed separation, strictly positive iff the rectangles do not meet.
    return max(a[0]-b[2], b[0]-a[2], a[1]-b[3], b[1]-a[3])


def main():
    centers = {}
    for line in (HERE / "centers.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            key, x, y = line.split()
            assert key not in centers
            centers[key] = (int(x), int(y))
    full = samples()
    assert set(centers) <= {v.loc for v in full}
    it = {v.loc: v.txt for v in samples("IT")}
    zl = {r.name: r for r in read(join=True)}
    sources = [*FILES.values()] + [STAGE / n for n in
        ["geometry.tsv", "annot_a.tsv", "annot_b.tsv", "frames/manual.tsv", "iv.py", "test.py"]]
    groups = Counter((*v.grp, v.kind) for v in full)
    taken = [v for v in full if v.loc in centers]
    print("ZL", len(full), "singleton", sum(n == 1 for n in groups.values()), "extra exclusions",
          [v.loc for v in full if groups[(*v.grp, v.kind)] > 1 and v.loc not in centers])
    print("taken", Counter(v.q for v in taken))
    print("groups", Counter((v.q, v.kind) for v in taken))
    assert all(zl[v.loc].hand == '1' and zl[v.loc].kind == 'Lf' and zl[v.loc].ill == 'P' for v in taken)
    assert min(Counter((*v.grp, v.kind) for v in taken).values()) >= 2
    measured = {}
    byscan = defaultdict(list)
    for v in taken:
        byscan[v.scan].append(v)
    errors = []
    for scan, data in byscan.items():
        assert len({v.q for v in data}) == 1
        file = STAGE / "photos" / (scan + ".jpg")
        sources.append(file)
        with Image.open(file) as im:
            assert im.mode == "RGB"
            w, h = im.size
            labels = list(boxes(scan, w, h))
            prior = {}
            for v in data:
                x, y = centers[v.loc]
                width, height = round(h * 0.04), round(h * 0.035)
                a, b = x-width//2, y-height//2
                box = (a, b, a+width, b+height)
                assert a >= 0 and b >= 0 and box[2] <= w and box[3] <= h
                clearance, nearest = min((gap(box, r), name) for name, r in labels)
                if clearance < 3:
                    errors.append((v.loc, nearest, clearance, box))
                for name, r in prior.items():
                    if gap(box, r) <= 0:
                        errors.append((v.loc, name, gap(box,r)))
                prior[v.loc] = box
                measured[v.loc] = [*box, round(clearance, 2), *pixels(im, box)]
    assert not errors, errors
    with (HERE / "measurements.tsv").open("w") as f:
        out = csv.writer(f, delimiter="\t", lineterminator="\n")
        out.writerow(["q", "panel", "row", "kind", "scan", "locus", "ZL", "IT", "width", "height",
                      "rank", "dy", "x0", "y0", "x1", "y1", "clearance"] + [f"v{i}" for i in range(45)])
        for v in taken:
            out.writerow([v.q, *v.grp, v.kind, v.scan, v.loc, v.txt, it.get(v.loc, ""),
                         *v.xy, *measured[v.loc]])
    with (HERE / "sources.sha256").open("w") as f:
        for path in sorted(sources):
            print(hashlib.sha256(path.read_bytes()).hexdigest(), " " + str(path.relative_to(STAGE.parents[1])), file=f)


if __name__ == "__main__":
    main()
