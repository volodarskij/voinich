"""Сравнение ручной разметки с geometry.tsv. Изменяет только comparison.tsv."""
import csv
from math import hypot
from pathlib import Path
from statistics import mean, median

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

def read_tsv(path):
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))

manual = read_tsv(HERE / "manual.tsv")
refs = {r["locus"]: r for r in manual}
rows = [r for r in read_tsv(ROOT / "geometry.tsv")
        if r["locus"].split(".")[0] in ("f88r", "f99v")]
assert len(refs) == len(manual) == len(rows) == 40
assert set(refs) == {r["locus"] for r in rows}
sizes = {}
for scan in {r["scan"] for r in rows}:
    with Image.open(ROOT / "photos" / (scan + ".jpg")) as im:
        sizes[scan] = im.size

results = []
for row in rows:
    loc = row["locus"]
    ref = refs[loc]
    left, right, yc = (int(ref[k]) for k in ("x0", "x1", "yc"))
    xc, w = (left+right)/2, right-left
    width, height = sizes[row["scan"]]
    assert 0 <= left < right <= width and 0 <= yc <= height
    sx, sy = width/int(row["width"]), height/int(row["height"])
    x0, x1 = (int(row[k])*sx for k in ("x0", "x1"))
    y0, y1 = (int(row[k])*sy for k in ("y0", "y1"))
    ax, ay = (x0+x1)/2, (y0+y1)/2
    dx, dy, dw = ax-xc, ay-yc, (x1-x0)-w
    x_overlap = max(0, min(right, x1) - max(left, x0))
    results.append(dict(locus=loc, scan=row["scan"], x0=left, x1=right, yc=yc, xc=xc, w=w,
                        auto_x0=x0, auto_x1=x1, auto_yc=ay, auto_xc=ax, auto_w=x1-x0,
                        dx=dx, dy=dy, dxy=hypot(dx, dy), dw=dw, dw_pct=100*dw/w,
                        x_overlap=x_overlap, note=ref["note"]))

with (HERE / "comparison.tsv").open("w", encoding="utf-8", newline="") as out:
    writer = csv.DictWriter(out, fieldnames=list(results[0]), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    for row in results:
        writer.writerow({k: f"{v:.2f}" if isinstance(v, float) else v for k,v in row.items()})

print("set n | median/mean/max abs(dx), abs(dy), dxy, abs(dw), abs(dw_pct)")
for key, data in [("f88r",[r for r in results if r["locus"].startswith("f88r.")]),
                  ("f99v",[r for r in results if r["locus"].startswith("f99v.")]),
                  ("all",results), ("without_36",[r for r in results if r["locus"] != "f99v.36"])]:
    print(key, len(data), end=" | ")
    for col in ("dx","dy","dxy","dw","dw_pct"):
        v = [abs(r[col]) for r in data]
        print(f"{median(v):.2f}/{mean(v):.2f}/{max(v):.2f}", end=" ")
    print()
for col in ("dx","dy","dxy","dw","dw_pct"):
    print(col, sorted(((r["locus"],round(r[col],2)) for r in results),
                      key=lambda t: -abs(t[1]))[:8])
