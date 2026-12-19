"""Optional extraction from local Explorer and Yale files. No spaces or predictions as input."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import json
import math
import zipfile

import numpy as np
from PIL import Image

D = Path(__file__).resolve().parent
ANALYSIS = D.parent.parent
ARCHIVE = ANALYSIS / 'stage30/refs/explorer.zip'
MAP_SHA = 'ab1a2a3d9d559a04412c9c694636c92eedcbcd67dcf467a6bf56312b5af59fc6'
SOURCES = ['stage34/hand/cache', 'stage34/views', 'stage35/trace/scans']


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def save(name, rows):
    with (D / name).open('w', encoding='utf8', newline='') as fp:
        out = csv.DictWriter(fp, fieldnames=rows[0].keys(), delimiter='\t', lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def baseline(bl, x):
    if bl[5]:
        u = (x - bl[6]) / bl[7]
        return bl[8] + u * (bl[9] + bl[10] * u)
    return bl[0] + x * bl[1]


def project(im, bl):
    # Ink occupancy is defined once per line, before pairing the glyphs.
    h = bl[4]
    x = np.arange(im.shape[1])
    y = np.rint(baseline(bl, x)).astype(int)
    offsets = np.arange(round(-1.10*h), round(.15*h)+1)
    rows = (y + offsets[:, None]).clip(0, im.shape[0]-1)
    strip = im[rows, x]
    paper = np.percentile(strip[:, bl[2]:bl[3]], 75)
    return [np.count_nonzero(strip < paper - delta, axis=0) >= 2 for delta in (60, 45, 75)]


def center(box):
    return (box[0] + box[2]) / 2


def valid(g, bl, shape):
    _, label, box, tier, *_ = g
    if tier != 'T1' or not box or len(label) != 1 or not 'a' <= label <= 'z':
        return False
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= shape[0] and 0 <= y0 < y1 <= shape[1]):
        return False
    h = bl[4]
    y = baseline(bl, center(box))
    return (.15*h <= x1-x0 <= 4*h and .25*h <= y1-y0 <= 7*h
            and y0 < y+.15*h and y1 > y-1.10*h)


def gap(dark, lbox, rbox):
    if any(dark[b[0]:b[2]].sum() < 2 for b in (lbox, rbox)):
        return ''
    # Connected runs over the half-open interval of columns between the two centers.
    a, b = [math.ceil(center(z)) for z in (lbox, rbox)]
    cuts = [-1, *np.flatnonzero(dark[a:b]), b-a]
    return int(max((v-u-1 for u, v in zip(cuts, cuts[1:])
                    if .2*(b-a) <= (u+1+v)/2 <= .8*(b-a)), default=0))


def extract(page, texts, f, output):
    shape = (f['width'], f['height'])
    assert f['folio'] == page and f['release'] == '1.3.1'
    sources = [ANALYSIS / s / (page+'.jpg') for s in SOURCES]
    scans = [s for s in sources if s.exists()]
    im, path, digest, url = None, '', '', ''
    if scans:
        assert len({sha(s) for s in scans}) == 1
        path, digest = str(scans[0].relative_to(ANALYSIS)), sha(scans[0])
        url = f['service'] + '/full/full/0/default.jpg'
        with Image.open(scans[0]) as jpg:
            assert jpg.size == shape
            im = np.array(jpg.getchannel('G'))

    byline = defaultdict(list)
    for g in f['glyphs']:
        # Word index is used only to look up the line. Never consume word edges.
        idx = f['words'][g[0]][1]
        byline[f['lines'][idx][0]].append(g)
    lines = {r[0]: r for r in f['lines']}
    counts = Counter()
    for key, text in texts.items():
        glyphs = byline[key]
        if ''.join(g[1] for g in glyphs) != text:
            counts['mismatch'] += 1
            continue
        _, kind, _, _, bl = lines[key]
        if f['grade'] not in ('A', 'B') or kind != 'P' or not bl or bl[-1] or not bl[4]:
            counts['no_line'] += 1
            continue
        h = bl[4]
        projections = project(im, bl) if im is not None else []
        k = 0
        for g, j in zip(glyphs, glyphs[1:]):
            k += len(g[1])
            if not (valid(g, bl, shape) and valid(j, bl, shape)):
                continue
            lbox, rbox = g[2], j[2]
            if not .25*h <= center(rbox) - center(lbox) <= 5*h:
                continue
            x = round((center(lbox) + center(rbox))/2)
            y = round(baseline(bl, x))
            ink, ink45, ink75 = [gap(dark, lbox, rbox) for dark in projections] or ('', '', '')
            output.append(dict(id=key, k=k, x=x, y=y, h=h, box=rbox[0]-lbox[2],
                               ink=ink, ink45=ink45, ink75=ink75))
            counts['box'] += 1
            counts['ink'] += ink != ''
            counts['auto'] += any(z[5] == ['auto-placed'] for z in (g, j))
    return dict(page=page, grade=f['grade'], lines=len(texts), mismatch=counts['mismatch'],
                no_line=counts['no_line'], cuts=sum(len(s)-1 for s in texts.values()),
                box=counts['box'], auto=counts['auto'], ink=counts['ink'], path=path,
                sha256=digest, url=url)


def main():
    pages = defaultdict(dict)
    with (D.parent / 'data/ZL_test.tsv').open(encoding='utf8') as fp:
        for r in csv.DictReader(fp, delimiter='\t'):
            pages[r['id'].split('.')[0]][r['id']] = r['text']
    assert sha(ARCHIVE) == MAP_SHA
    output = []
    with zipfile.ZipFile(ARCHIVE) as data:
        manifest = [extract(p, t, json.loads(data.read(f'data/v1/folio/{p}.json')), output)
                    for p, t in pages.items()]
    save('measurements.tsv', output)
    save('sources.tsv', manifest)
    for key in ('lines', 'mismatch', 'no_line', 'cuts', 'box', 'auto', 'ink'):
        print(key, sum(r[key] for r in manifest))


if __name__ == '__main__':
    main()
