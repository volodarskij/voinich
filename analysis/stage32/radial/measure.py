"""Independent geometric segmentation of Yale f57v. Run from this directory."""
from PIL import Image
import numpy as np
from hashlib import sha256
from pathlib import Path
src = Path('f57v.jpg')
assert sha256(src.read_bytes()).hexdigest() == '2bf46dbeaaaab4a97075f46f503582da0eef2b352eb92277d7a3b6db1a3a0b8c'
print(sha256(src.read_bytes()).hexdigest())
im = Image.open(src)
sx, sy = (im.width / 1486, im.height / 1850)
Y = np.array(im.convert('L'), dtype=float)
k = 5760
angle = np.arange(k) * 360 / k

def sample(x, y):
    radius = np.arange(393, 508, 0.5)
    X = sx * (x + radius[:, None] * np.sin(np.deg2rad(angle))) - 0.5
    Z = sy * (y - radius[:, None] * np.cos(np.deg2rad(angle))) - 0.5
    return (radius, Y[np.round(Z).astype(int), np.round(X).astype(int)])

def smooth(x, w):
    return sum((np.roll(x, i) for i in range(-w, w + 1))) / (2 * w + 1)

def field(x=846, y=715, r1=432, r2=472):
    r, A = sample(x, y)
    bg = smooth(np.median(A, axis=0), 32)
    C = bg - A
    for ax in (0, 1, 0, 1):
        C = (2 * C + np.roll(C, 1, ax) + np.roll(C, -1, ax)) / 4
    return C[(r >= r1) & (r <= r2)]

def clusters(C, T=18, minsize=40):
    pts = set(map(tuple, np.argwhere(C > T).tolist()))
    components = []
    while pts:
        x, y = pts.pop()
        stack = [(x, y)]
        for a, b in stack:
            for i in [a - 1, a, a + 1]:
                for j in [b - 1, b, b + 1]:
                    if (i, j % k) in pts:
                        pts.remove((i, j % k))
                        stack.append((i, j))
        if len(stack) >= minsize:
            z = np.array(stack)
            z[:, 1] -= int(np.floor(z[:, 1].mean() / k)) * k
            components.append(z)
    return sorted(components, key=lambda z: z[:, 1].mean())

def links(G, cut=28):
    L = []
    for i, a in enumerate(G):
        for j in range(i + 1, len(G)):
            b = G[j]
            dx = b[:, 1].mean() - a[:, 1].mean()
            if dx > k / 2:
                b = b - [0, k]
            if b[:, 1].min() - a[:, 1].max() > cut or a[:, 1].min() - b[:, 1].max() > cut:
                continue
            x = a[(a[:, 1] >= b[:, 1].min() - cut) & (a[:, 1] <= b[:, 1].max() + cut)]
            y = b[(b[:, 1] >= x[:, 1].min() - cut) & (b[:, 1] <= x[:, 1].max() + cut)]
            d2 = np.min((x[:, 0, None] - y[:, 0]) ** 2 + (x[:, 1, None] - y[:, 1]) ** 2)
            if d2 <= cut ** 2:
                L.append((np.sqrt(d2), i, j))
    return sorted(L)

def merge(G, L):
    sets = [{i} for i in range(len(G))]
    for d, i, j in L:
        joined = sets[i] | sets[j]
        for ii in joined:
            sets[ii] = joined
    out = []
    for i, grp in enumerate(sets):
        if i != min(grp):
            continue
        z = np.vstack([G[ix] for ix in sorted(grp)])
        z[:, 1] = (z[:, 1] - int(G[i][:, 1].mean()) + k // 2) % k - k // 2 + int(G[i][:, 1].mean())
        z[:, 1] -= int(np.floor(z[:, 1].mean() / k)) * k
        out.append(z)
    return sorted(out, key=lambda z: z[:, 1].mean())

def run(C, T=18, M=40):
    G = clusters(C, T, M)
    L = links(G)
    return (G, L)

def interpret(G, L, maxd=10, anc=2):
    A = []
    for d, i, j in L:
        vi = G[i][:, 1].mean() / 16
        vj = G[j][:, 1].mean() / 16
        if d <= maxd or (d <= maxd * 2 and abs((vi - vj + 180) % 360 - 180) <= anc):
            A.append((d, i, j))
    return merge(G, A)

def counts(Q):
    cent = np.array([z[:, 1].mean() / 16 for z in Q]) % 360
    return np.histogram((cent - 20) % 360, [0, 90, 177, 260, 360])[0].tolist()

def centers(Q):
    return np.array([z[:, 1].mean() / 16 for z in Q]) % 360

def report(Q, label):
    import csv
    Q = sorted(Q, key=lambda z: (z[:, 1].mean() / 16 - 20) % 360)
    c = centers(Q)
    bbox = np.array([(z[:, 1].min() + z[:, 1].max()) / 32 for z in Q]) % 360
    steps = (np.roll(c, -1) - c) % 360
    print(label, 'n', len(c), 'sectors', counts(Q), 'quadrants', np.histogram(c, [0, 90, 180, 270, 360])[0])
    anchors = np.cumsum([0] + counts(Q)[:-1])
    print('anchors', c[anchors].round(2), 'spans', ((np.roll(c[anchors], -1) - c[anchors]) % 360).round(2))
    for start, end in zip(anchors, [*anchors[1:], len(c)]):
        local = steps[start:end]
        err = np.cumsum(local - local.mean())
        print('Sector mean step, SD, maxAbs offset relative to its own anchors', np.round([local.mean(), local.std(), np.abs(err).max()], 3))
    for title, u in [('centroid', c), ('box midpoint', bbox)]:
        delta = (np.roll(u, -1) - u) % 360
        ref = 360 / len(u)
        err = (u - 20) % 360 - np.arange(len(u)) * ref
        err -= err.mean()
        print(title, 'step min mean max SD, CV, grid rms maxAbs', np.round([delta.min(), delta.mean(), delta.max(), delta.std(), delta.std() / ref, np.mean(err ** 2) ** 0.5, np.abs(err).max()], 3))
    with open(label + '.csv', 'w', encoding='utf-8', newline='') as f:
        out = csv.writer(f)
        out.writerow(['sector', 'rank', 'center_deg', 'midpoint_deg', 'width_deg', 'height_preview_px', 'area_samples', 'x_preview', 'y_preview', 'next_step_deg', 'next_distance_samples'])
        for i, z in enumerate(Q):
            sec = int(np.sum(anchors <= i))
            a, b = z.T
            r = 432 + a.mean() / 2
            phi = np.deg2rad(c[i])
            h = Q[(i + 1) % len(Q)]
            m = h[:, 1] - b.mean()
            m = h[:, 1] - np.round(np.mean(m) / k) * k
            d = np.sqrt(np.min((a[:, None] - h[:, 0]) ** 2 + (b[:, None] - m) ** 2))
            out.writerow([sec, 1 + i - anchors[sec - 1], round(c[i], 3), round(bbox[i], 3), round(np.ptp(b) / 16, 3), np.ptp(a) / 2, len(a), round(846 + r * np.sin(phi), 2), round(715 - r * np.cos(phi), 2), round(steps[i], 3), round(d, 2)])
if __name__ == '__main__':
    import csv
    from collections import Counter
    C = field()
    G, L = run(C)
    print('Components at T=18, M=40:', len(G))
    report(interpret(G, L, 10), 'main')
    report(interpret(G, L, 9), 'split')
    print('T=18, M=40, near-critical component pairs')
    for d, i, j in L:
        if 8 < d < 15.1:
            print(round(float(d), 2), *(f'{G[z][:, 1].mean() / 16:.2f}deg n={len(G[z])}' for z in [i, j]))
    patterns = Counter()
    with open('sensitivity.csv', 'w', encoding='utf-8', newline='') as f:
        out = csv.writer(f)
        out.writerow(['T', 'M', 'D', 'S1', 'S2', 'S3', 'S4', 'total', 'at_210_212', 'at_219_224', 'at_302_306', 'step_sd_deg'])
        for t in (12, 14, 16, 18, 20, 22):
            for m in (30, 40, 50):
                G, L = run(C, t, m)
                for d in (8, 9, 10, 11, 12, 13, 14):
                    Q = interpret(G, L, d)
                    c = centers(Q)
                    delta = (np.roll(c, -1) - c) % 360
                    n = counts(Q)
                    if 14 <= t <= 22:
                        patterns[tuple(n)] += 1
                    out.writerow([t, m, d, *n, len(Q), *[np.sum((c >= a) & (c <= b)) for a, b in [(210, 212), (219, 224), (302, 306)]], round(delta.std(), 3)])
    print('Pattern counts (T=14..22):', patterns.most_common())
    for x, y in [(844, 715), (848, 715), (846, 713), (846, 717)]:
        G, L = run(field(x, y))
        print('Center check', x, y, counts(interpret(G, L)))
    with open('sensitivity.csv',encoding='utf-8',newline='') as f:
        rows = list(csv.DictReader(f))
    for desc, data in [('T>=14', [r for r in rows if int(r['T'])>=14]), ('T=12', [r for r in rows if int(r['T'])==12])]:
        print(desc, len(data), 'sets. At least one center at 210-212, two at 219-224, at least one at 302-306',
              sum(int(r['at_210_212'])>0 for r in data),
              sum(int(r['at_219_224'])==2 for r in data),
              sum(int(r['at_302_306'])>0 for r in data))
    for label in ('main', 'split'):
        with open(label+'.csv',encoding='utf-8',newline='') as f:
            data = list(csv.DictReader(f))
        assert abs(sum(float(r['next_step_deg']) for r in data)-360) < 0.05
        for sec in '1234':
            ranks = [int(r['rank']) for r in data if r['sector']==sec]
            assert ranks == list(range(1, len(ranks)+1))
