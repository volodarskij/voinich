"""Export every selected Explorer location and its Yale IIIF URL."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from source import *


D = B / 'glyph'
TARGETS = 'f75v.44.w5 f75v.47.w5 f78v.22.w8 f78v.23.w6 f84v.16.w2 f84v.16.w11'.split()

def select(p):
    f = fol(p)
    for i, w in enumerate(f['words']):
        name, j, _, s = w[:4]
        ws = [w]
        if s == 'ol' and i+1 < len(f['words']):
            v = f['words'][i+1]
            if j == v[1]:
                ws += [v]
                s += v[3]
        if s not in ('olchedy', 'olshedy'):
            continue
        if name not in TARGETS and any(u[3] != u[4] or u[3] != u[5] for u in ws):
            continue
        line, _, _, box, _ = f['lines'][j]
        x, y = max(0,box[0]-75), max(0,box[1]-45)
        region = [x, y, min(f['width'],box[2]+75)-x, min(f['height'],box[3]+45)-y]
        g = [a for a in f['glyphs'] if i <= a[0] < i+len(ws)][:3]
        assert [a[1] for a in g] == ['o','l',s[2:4]]
        yield name, '.'.join(t[3] for t in ws), line, region, g

items = [a for p in ('f75v','f78v','f84v') for a in select(p)]
raw = {r.name:r for r in read()}
assert set(TARGETS) <= {a[0] for a in items}
rows = []
for name, text, line, reg, g in items:
    j = int(name.split('.w')[1])-1
    r = raw[line]
    assert r.words[j:j+1+text.count('.')] == text.split('.')
    if '.' in text:
        text = text.replace('.',r.cuts[j])
    role = 'target' if name in TARGETS else ('split' if '.' in text else 'joined')
    def coords(vals):
        return ','.join(map(str,vals))
    rows.append(dict(id=name,role=role,ZL=text,tiers='/'.join(z[3] for z in g),
                     o=coords(g[0][2]),l=coords(g[1][2]),next=coords(g[2][2]),
                     region=coords(reg),file='lines/'+line+'.jpg',
                     url=url(line.split('.')[0],coords(reg))))
write(D/'map.tsv',rows)
