"""Проверка профилей по снимкам без модификации пикселей."""
from collections import defaultdict
from pathlib import Path
from multiprocessing import Pool
from zipfile import ZipFile
from PIL import Image
import csv, json, hashlib, os
import numpy as np
import cv2 as cv

D = Path(__file__).resolve().parent
S = D.parent
ARCH = S.parent / 'stage30/refs/explorer.zip'
cv.setNumThreads(1)


def read(path):
    with open(path) as f:
        return list(csv.DictReader(f, delimiter='\t'))


def histogram(a, b, weight=None):
    hi = np.maximum(a, b)
    return np.bincount(hi * (hi+1)//2 + np.minimum(a, b), weights=weight, minlength=78)


def soft(x, y):
    a, b = np.floor([x, y]).astype(int)
    u, v = x-a, y-b
    return (histogram(a % 12, b % 12, (1-u)*(1-v))
            + histogram((a+1) % 12, b % 12, u*(1-v))
            + histogram(a % 12, (b+1) % 12, (1-u)*v)
            + histogram((a+1) % 12, (b+1) % 12, u*v))


def profile(a):
    return np.sqrt(a / a.sum())


def one(crop, slope):
    # Считаем углы в плоскости с направлением y вверх.
    h, w = crop.shape
    blur = cv.GaussianBlur(crop, (3, 3), 0.7)
    mask = cv.threshold(blur, 0, 1, cv.THRESH_BINARY_INV | cv.THRESH_OTSU)[1]
    rings = cv.findContours(mask, cv.RETR_LIST, cv.CHAIN_APPROX_NONE)[0]
    points = np.concatenate([np.stack([np.roll(c[:, 0], k, axis=0)
                                       for k in (0, 6, -6)], axis=0)
                             for c in rings if len(c) >= 18], axis=1)
    interior = ((points > 0) & (points < [w-1, h-1])).all(axis=-1)
    keep = interior[0]
    dx, dy = np.moveaxis((points[1:]-points[0])[:, keep, :], -1, 0)
    phi = np.arctan2(-dy, dx)*6/np.pi
    # В пикселях y растёт вниз, знак поправки поэтому положителен.
    adj = phi + np.arctan(slope)*6/np.pi
    raw = histogram(*(np.floor(phi + .5).astype(int) % 12))
    hard = histogram(*(np.floor(adj + .5).astype(int) % 12))
    gap = abs((phi[0]-phi[1]+6) % 12 - 6)
    bend = np.bincount(np.floor(gap+.5).astype(int), minlength=7)
    ii = interior[:, keep].all(axis=0)
    clear = profile(soft(*adj[:, ii])) if ii.sum() >= 10 else np.full(78, np.nan)
    return np.r_[profile(raw), profile(hard), profile(soft(*phi)), profile(soft(*adj)),
                 profile(bend), clear, slope]


def page(item):
    p, entries, sha = item
    path = S/'cache'/(p+'.jpg')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha
    with Image.open(path) as im:
        px = np.array(im.convert('RGB'))[:, :, 1].copy()
    with ZipFile(ARCH) as f:
        fdata = json.loads(f.read('data/v1/folio/'+p+'.json'))
    data = {a[0]: a[4] for a in fdata['lines']}
    values = []
    for i, t in entries:
        x, y, w, h = (int(t[col]) for col in ('x', 'y', 'w', 'h'))
        bl = data[t['line']]
        slope = (bl[1] or 0.) if bl else 0.
        if bl and bl[5] and bl[7]:
            u = (x+w/2-bl[6])/bl[7]
            slope = (bl[9] + 2*u*bl[10])/bl[7]
        values.append(one(px[y:y+h, x:x+w].copy(), slope))
    return [i for i, t in entries], np.array(values)


def main():
    grouped = defaultdict(list)
    for i, t in enumerate(read(S/'ink/all.tsv')):
        grouped[t['p']].append((i,t))
    sha = {r['p']:r['sha256'] for r in read(S/'originals.tsv')}
    x = np.load(S/'ink/all.npz')['x']
    y = np.empty((len(x), 398))
    with Pool(4) as worker:
        for index, rows in worker.imap_unordered(page, [(k,v,sha[k]) for k,v in grouped.items()]):
            y[index] = rows
    print('Максимальная ошибка', np.abs(y[:,:78]-x[:,:78]).max())
    assert np.allclose(y[:,:78],x[:,:78],atol=1.e-7)
    np.savez_compressed(D/'recomputed.npz', corrected=y[:,78:156].astype('f'),
                        soft=y[:,156:234].astype('f'), corrected_soft=y[:,234:312].astype('f'),
                        angle=y[:,312:319].astype('f'), interior=y[:,319:397].astype('f'),
                        local_slope=y[:,397])


if __name__ == '__main__':
    main()
