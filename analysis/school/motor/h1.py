"""One held-out physical surface of H1, using stage38 pixel measurements unchanged."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from motor import HERE, QUIRES, load, measure, write
from audit import diff, METRICS

PAGES = ('f57r', 'f66v')
TARGETS = ('D2', 'E1', 'E2', 'F3', 'G2')


def extract():
    sys.path.insert(0, str(HERE.parents[1] / 'stage38'))
    import measure as pixels
    from PIL import Image
    pixels.B = HERE.parents[1] / 'stage34/hand'
    allrows, arrays = [], []
    for p in PAGES:
        f = pixels.fol(p)
        assert [f[k] for k in ('hand', 'bifolio', 'section', 'language')] == ['5', 'H1', 'H', 'B']
        with Image.open(pixels.B / 'cache' / (p+'.jpg')) as im:
            assert im.size == (f['width'], f['height'])
        rows, array = pixels.collect(p)
        allrows.extend(rows)
        arrays.append(array)
    write('h1_boxes.tsv', allrows)
    np.savez_compressed(HERE / 'h1.npz', x=np.concatenate(arrays))


def run():
    x, groups, hands = load()
    assert tuple(sorted(s for s in hands if hands[s] == '2')) == TARGETS
    with (HERE / 'h1_boxes.tsv').open(encoding='utf-8') as file:
        boxes = list(csv.DictReader(file, delimiter='\t'))
    with np.load(HERE / 'h1.npz') as data:
        hx = data['x']
    assert len(boxes) == len(hx)
    for i, r in enumerate(boxes):
        assert r['sheet'] == 'H1' and r['p'] in PAGES
        assert tuple(hx[i,127:129]) == (int(r['h']), int(r['w']))
        groups['H1', r['p'], r['g'], r['pre'], r['post']].append(len(x)+i)
    x = np.concatenate([x, hx])
    output = []
    for q in QUIRES:
        cells = measure(x, groups, transfer=q)
        for subset in [PAGES, PAGES[:1], PAGES[1:]]:
            by = defaultdict(lambda: defaultdict(list))
            for r in cells:
                if r['sheet'] == 'H1' and r['page'] not in subset:
                    continue
                by[r['sheet']][r['glyph'],r['pre'],r['post']].append(r)
            for s in TARGETS:
                if s[0] != q:
                    continue
                used = {}
                row = dict(sample='+'.join(subset), other=s)
                for metric in METRICS:
                    score, n = diff(by, s, 'H1', metric, used)
                    row['glyphs'] = n
                    row[metric] = score
                row['H1_tokens'] = sum(r['tokens'] for r in used.values() if r['sheet']=='H1')
                row['triples'] = len(set(by['H1']) & set(by[s]))
                row['raw_pass'] = int(n >= 4 and row['contour'] > 0 and row['grid'] > 0)
                row['adj_pass'] = int(n >= 4 and row['contour_adj'] > 0 and row['grid_adj'] > 0)
                output.append(row)
    write('h1.tsv', output)
    joint = [r for r in output if r['sample'] == '+'.join(PAGES)]
    assert len(joint) == len(TARGETS)
    for name in ('raw_pass','adj_pass'):
        n = sum(r[name] for r in joint)
        f3, = [r[name] for r in joint if r['other'] == 'F3']
        print(name, n, 'of 5, F3', f3, 'pass', bool(n >= 4 and f3))


if __name__ == '__main__':
    if '--extract' in sys.argv:
        extract()
    run()
