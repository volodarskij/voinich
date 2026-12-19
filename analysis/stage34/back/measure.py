"""Numerical registration of f116r against f116v. No image output.

Coordinates refer to zero-based RIT PCA pixels. Luma uses PIL L.
Source arrays and files are read-only. Rows ending in _xy are RIT pixels.
"""
import csv
import hashlib
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image

cv.setNumThreads(3)
HERE = Path(__file__).resolve().parent
BASE = HERE.parent
FILES = {"f116r": BASE / "views/f116r.jpg",
         "PSC": BASE / "ms/Voynich_116v_PSC.jpg",
         "PCA": next((BASE / "ms").glob("Voynich_116v_bands*.jpg"))}
u, v = np.mgrid[-90:91, -90:91]
CONTROLS = (u**2 + v**2 >= 24**2) & (u % 10 == 0) & (v % 10 == 0)
X0, Y0 = 1780, 700
Y, X = np.mgrid[Y0:2300, X0:3700].astype("float32")


def save(name, rows):
    with (HERE / (name + ".tsv")).open("w") as out:
        w = csv.DictWriter(out, fieldnames=rows[0].keys(), delimiter="\t")
        w.writeheader()
        w.writerows(rows)


def read(name):
    with Image.open(FILES[name]) as im:
        a = np.asarray(im.convert("L"))
    if name == "PSC":
        return a[::-1, ::-1]
    if name == "f116r":
        return a[:, ::-1]
    return a


def blur(a, sigma):
    return cv.GaussianBlur(np.asarray(a, "float32"), (0, 0), sigma)


def band(a, s, ratio=6):
    return blur(a, s * ratio) - blur(a, s)


def field(a):
    return np.clip(band(a, 1.8), -5, 6)


def dark(r, cut=110):
    # Reject isolated flecks, as well as dark backgrounds with low local contrast.
    mask = (r < cut) & ((blur(r, 10) - r) > 13)
    _, labels, stats, _ = cv.connectedComponentsWithStats(mask.astype("uint8"))
    keep = stats[:, -1] >= 10
    keep[0] = False
    return keep[labels].astype("float32")


def sample(a, xy):
    return cv.remap(a, *(v.astype("float32") for v in xy), cv.INTER_LINEAR)


def seed(x, y):
    # Approximation from a coarse grid outside the local test region.
    return ((x - (1593 + .040 * (x - 2600) - .003 * (y - 1350))) / 1.8,
            (y - (372 + .012 * (x - 2600) + .033 * (y - 1350))) / 1.8)


def compare(t, ref, box, reach=90, mask=None):
    x, y, w, h = box
    roi = np.s_[y:y+h, x:x+w]
    search = ref[y-reach:y+h+reach, x-reach:x+w+reach]
    assert search.shape == (h + 2 * reach, w + 2 * reach)
    kwargs = {} if mask is None else dict(mask=mask[roi].astype("uint8"))
    return cv.matchTemplate(search, t[roi], cv.TM_CCOEFF_NORMED, **kwargs)


def peak(c, reach):
    i = len(c) // 2
    s = slice(i - reach, i + reach + 1)
    _, v, _, (x, y) = cv.minMaxLoc(c[s, s])
    return x - reach, y - reach, v


def summary(c):
    value = c[90, 90]
    controls = c[CONTROLS]
    assert np.isfinite(controls).all() and np.isfinite(value)
    return dict(ncc=round(float(value), 5), q95=round(float(np.quantile(controls, .95)), 5),
                max_null=round(float(controls.max()), 5), ge=int((controls >= value).sum()),
                n_control=len(controls))


def registration(tests, rfield):
    # Fit a polynomial in displacement around the seed, away from the test boxes.
    ref = np.clip(sample(rfield, seed(X, Y)), -12, 28)
    rows = []
    for y in [830, 1260, 1700, 1880]:
        for x in range(1950, 3410, 180):
            if y == 1260 and 2280 - 170 < x < 2900:
                continue
            box = x - X0, y - Y0, 170, 170
            candidates = [(*peak(compare(t, ref, box, 25), 25), name)
                          for name, t in tests.items()]
            dx, dy, v, name = max(candidates, key=lambda a: a[2])
            rows.append(dict(x=x+85, y=y+85, dx=dx, dy=dy, best=name, peak=round(v, 5),
                             used=int(v > .16 and max(abs(dx), abs(dy)) < 18)))
    save("anchors", rows)

    def terms(x, y):
        u, v = (x - 2600) / 500, (y - 1350) / 500
        return [1 + 0 * u, u, v, u * v, u**2, v**2]

    x, y, dx, dy = np.array([[a[k] for k in ("x", "y", "dx", "dy")]
                             for a in rows if a["used"]]).T
    coef = np.linalg.lstsq(np.array(terms(x, y)).T, np.stack((dx, dy), axis=1), rcond=None)[0]

    def predict(x, y):
        t = terms(x, y)
        dx, dy = [sum(e * f for e, f in zip(col, t)) for col in coef.T]
        return seed(x + dx, y + dy)

    return predict


def local_validate(tests, rfield, strong, p, predict):
    boxes = [(x, y, 180, h) for x in (2320, 2500, 2680)
             for y, h in ((1180, 90), (1450, 160))]
    boxes += [(2320, 1270, 170, 180), (2710, 1270, 150, 180)]
    ref = np.clip(sample(rfield, predict(X, Y)), -12, 28)
    # Check directionality using only strong f116r marks in f116v light areas.
    exposed = cv.dilate((p < 134).astype("uint8"), np.ones((9, 9), np.uint8)) == 0
    ib = sample(strong, predict(X, Y))
    rows, means, offsets = [], [], []

    def evaluate(group, ref, mask, boxes, ib):
        for name, t in tests.items():
            responses = []
            for x, y, w, h in boxes:
                box = x - X0, y - Y0, w, h
                roi = np.s_[y-Y0:y-Y0+h, x-X0:x-X0+w]
                usable = np.ones((h, w), bool) if mask is None else mask[roi]
                mass = int(np.sum(ib[roi] * usable))
                c = compare(t, ref, box, mask=mask)
                dx, dy, val = peak(c, 17)
                used = group == "texture" or mass >= 100
                if used:
                    responses.append(c)
                if group == "texture" and val >= .20:
                    offsets.append((dx, dy))
                rows.append(dict(group=group, image=name, x=x, y=y, w=w, h=h,
                                 exposed_px=int(usable.sum()), dark_px=mass, used=int(used),
                                 **summary(c), dx=dx, dy=dy, peak=round(val, 5)))
            means.append(dict(group=group, image=name, n=len(responses),
                              **summary(np.mean(responses, axis=0))))

    evaluate("texture", ref, None, boxes, ib)
    evaluate("strong", band(-ib, 2.1, 5), exposed, boxes, ib)
    # Keep validation scores above unchanged. Use residuals for local refinement.
    d = np.median(offsets, axis=0)
    e = int(np.ceil(np.max(np.linalg.norm(offsets - d, axis=1))))
    print("Local correction and empirical radius", d, e, "n", len(offsets))
    print("Median residual length after correction", np.median(np.linalg.norm(offsets - d, axis=1)))

    def final(x, y):
        return predict(x + float(d[0]), y + float(d[1]))

    ib = sample(strong, final(X, Y))
    evaluate("below", band(-ib, 2.1, 5), exposed, [(2510, 1385, 195, 65)], ib)
    save("local", rows)
    save("local_means", means)
    return final, e


def lower(tests, rfield, strong):
    # Held-out horizontal strips in the lower half. Fit only on neighbouring strips.
    # Initial displacement estimates inferred in coarse registration.
    train = (2650, 3300, 4000, 4700, 5400)
    y_test = (3080, 3750, 4450, 5150)
    cols = list(range(2100, 5500, 500))
    records = []
    sums = {}
    for x in cols:
        shifts = []
        for y in train:
            tx = 1597 + .039 * (x - 2600) - .002 * (y - 2650)
            ty = 425 + .009 * (x - 2600) + .030 * (y - 2650)
            yy, xx = np.mgrid[y-40:y+420, x-40:x+420].astype("float32")
            ref = np.clip(sample(rfield, ((xx-tx)/1.8, (yy-ty)/1.8)), -12, 28)
            a = tests["PCA"][y-40:y+420, x-40:x+420]
            c = compare(field(a), ref, (40, 40, 380, 380), 40)
            dx, dy, val = peak(c, 40)
            shifts.append([tx-dx, ty-dy, val])
        for j, y in enumerate(y_test):
            a, b = shifts[j:j+2]
            k = (y + 85 - train[j] - 190) / (train[j+1] - train[j])
            tx, ty = ((1-k)*np.array(a) + k*np.array(b))[:2]
            yy, xx = np.mgrid[y-90:y+260, x-90:x+470].astype("float32")
            ib = sample(strong, ((xx-tx)/1.8, (yy-ty)/1.8))
            ref = band(-ib, 2.1, 5)
            mass = int(ib[90:260, 90:470].sum())
            used = min(a[2], b[2]) > .12 and mass >= 100
            for name, t in tests.items():
                target = field(t[y-42:y+212, x-42:x+422])
                c = cv.matchTemplate(ref, target[42:-42, 42:-42], cv.TM_CCOEFF_NORMED)
                records.append(dict(image=name, x=x, y=y, a=round(a[2], 4), b=round(b[2], 4),
                                    dx=round(tx, 2), dy=round(ty, 2), dark_px=mass,
                                    used=int(used), **summary(c)))
                for group in (["all", "stable"] if used else ["all"]):
                    sums.setdefault((name, group), []).append(c)
    save("lower", records)
    save("lower_means", [dict(image=n, group=g, n=len(cs), **summary(np.mean(cs, axis=0)))
                         for (n, g), cs in sums.items()])


def components(p, threshold):
    roi = p[1310-Y0:1400-Y0, 2520-X0:2710-X0]
    _, idx, st, centers = cv.connectedComponentsWithStats((roi < threshold).astype("uint8"))
    results = []
    for i in np.argsort(centers[:, 0]):
        if not i or st[i, -1] < 100:
            continue
        cs, _ = cv.findContours((idx == i).astype("uint8"), cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE)
        points = np.column_stack(np.where(idx == i)[::-1])
        results.append((cs[0][:, 0, :] + [2520, 1310], points + [2520, 1310]))
    assert len(results) == 4
    return dict(zip(["first", "between", "second", "after"], results))


def distances(r, p, predict, e):
    # Work in a small target grid plus padding for distances and null shifts.
    ymin, xmin = 1140, 2370
    yy, xx = np.mgrid[ymin:1580, xmin:2860].astype("float32")
    rows = []
    checks = []
    small = u**2 + v**2 <= e**2
    for threshold in (100, 110, 120, 130, 140):
        proj = sample(dark(r, threshold), predict(xx, yy))
        back = proj >= .5
        d = cv.distanceTransform((~back).astype("uint8"), cv.DIST_L2, cv.DIST_MASK_PRECISE)
        by, bx = np.where(back)
        for limit in (112, 118, 123):
            for name, (c, pts) in components(p, limit).items():
                x, y = (c - [xmin, ymin]).T
                px, py = (pts - [xmin, ymin]).T
                cd = d[y, x]
                lengths = np.hypot(*np.diff(c, axis=0, append=c[:1]).T)
                # Split each polygon edge equally between its endpoints.
                weights = (lengths + np.roll(lengths, 1)) / 2
                first = np.argmin(cd)
                k = np.argmin((bx-x[first])**2 + (by-y[first])**2)
                mx, my = int(bx[k] + xmin), int(by[k] + ymin)
                rx, ry = predict(mx, my)
                hits = c[cd <= e]
                near = "" if not len(hits) else ",".join(map(str, [*hits.min(0), *hits.max(0)]))
                rows.append(dict(recto_cut=threshold, psc_cut=limit, item=name, pixels=len(pts),
                                 overlap=int(back[py, px].sum()), min_dist=round(float(cd.min()), 3),
                                 front_x=c[first, 0], front_y=c[first, 1], back_x=mx, back_y=my,
                                 yale_x=round(2558-rx, 2), yale_y=round(ry, 2), near_bounds=near,
                                 **{f"far_{err}": round(float((cd > err) @ weights / weights.sum()), 4)
                                    for err in (0, 5, e, 10, 12)}))
                if (threshold, limit) == (110, 118):
                    overlaps = back[py[:, None]+u[CONTROLS], px[:, None]+v[CONTROLS]].sum(axis=0)
                    uncertain = back[py[:, None]+u[small], px[:, None]+v[small]].sum(axis=0)
                    checks.append(dict(item=name, n=len(pts), observed=int(back[py, px].sum()),
                                       low=int(uncertain.min()), high=int(uncertain.max()),
                                       n_local=len(uncertain), n_null=len(overlaps),
                                       null_50=float(np.median(overlaps)),
                                       null_95=round(float(np.quantile(overlaps, .95)), 2)))
    save("overlap", checks)
    save("distances", rows)
    for x, y in [(2561, 1366), (2649, 1358)]:
        a, b = predict(x, y)
        print((x, y), "-> Yale", float(2558-a), float(b))


def main():
    save("inputs", [dict(file=f.name, sha256=hashlib.sha256(f.read_bytes()).hexdigest())
                    for f in FILES.values()])
    r = read("f116r")
    rfield = band(r, 1)
    strong = dark(r)
    tests = {name: read(name) for name in ("PSC", "PCA")}
    local = {name: a[Y0:2300, X0:3700] for name, a in tests.items()}
    crop = {name: field(a) for name, a in local.items()}
    predict = registration(crop, rfield)
    final, e = local_validate(crop, rfield, strong, local["PSC"], predict)
    distances(r, local["PSC"], final, e)
    lower(tests, rfield, strong)


if __name__ == "__main__":
    main()
