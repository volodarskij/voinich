"""Read the cached Yale photograph and the existing Explorer glyph map. No network or image writes."""
import csv
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from zipfile import ZipFile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
JPG = BASE / 'stage38/cache/f84r.jpg'
assert sha256(JPG.read_bytes()).hexdigest() == '7e8fa7c29b6c6ab462ad5359bdabfcd60505622700f6e5cb18478d20cbd79fbe'
with ZipFile(BASE / 'stage30/refs/explorer.zip') as archive:
    folio = json.loads(archive.read('data/v1/folio/f84r.json'))
with Image.open(JPG) as im:
    assert im.size == (folio['width'], folio['height']) == (2753, 3745)
    scan = np.asarray(im).mean(axis=2)
words = folio['words']
lines = folio['lines']
target = {'f84r.22','f84r.23','f84r.24'}
with (BASE/'stage61/out/manuscript.tsv').open() as f:
    readings = {r['locus']:r for r in csv.DictReader(f, delimiter='\t') if r['page']=='f84r'}
chars = defaultdict(list)
for g in folio['glyphs']:
    chars[words[g[0]][1]].append(g)

def reliable(g):
    return g[2] is not None and g[3] in ('T1', 'TA')

def project(x, y, h, height=1, delta=60, exclude=()):
    # Horizontal space passing through x, bounded by dark columns on both sides.
    a,b = round(x-4*h),round(x+4*h)
    top,bottom = round(y-height*h/2),round(y+height*h/2)
    roi = scan[round(y-1.5*h):round(y+1.5*h),a:b]
    limit = np.percentile(roi,75)-delta
    counts = (scan[top:bottom,a:b]<limit).sum(axis=0)
    for i,j in exclude:
        if top<=j<bottom and a<=i<b and scan[j,i]<limit:
            counts[i-a]-=1
    dark = np.flatnonzero(counts>=2)+a
    left, right = dark[dark<x], dark[dark>=x]
    if not len(left) or not len(right):
        return '', '', ''
    return int(right[0]-left[-1]-1),int(left[-1]+1),int(right[0])

def generate():
    for k, glyphs in chars.items():
        name,kind,_,_,baseline = lines[k]
        if kind!='P' or not baseline:
            continue
        h=baseline[4]
        anchors = [((box[0]+box[2])/2,box[3]) for g in glyphs
                   if reliable(g) and g[1] in ('o','a','e','i','d','ch','sh') for box in [g[2]]]
        for g,r in zip(glyphs,glyphs[1:]):
            if not reliable(g) or not reliable(r):
                continue
            lword, rword = words[g[0]],words[r[0]]
            if g[0]==r[0]:
                kind='inside'
            elif lword[6]==rword[6]:
                kind='comma'
            else:
                kind='dot'
            boxgap=r[2][0]-g[2][2]
            if abs(boxgap)>4*h or g[2][0]>=r[2][0]:
                continue
            x=round((g[2][2]+r[2][0])/2)
            near = sorted((abs(ax-x),ay) for ax,ay in anchors if abs(ax-x)<6*h)[:3]
            if not near:
                continue
            y=median(ay for _,ay in near)-h/2
            width,a,b=project(x,y,h)
            if width=='':
                continue
            agree = all(w[3]==w[4] for w in (lword,rword))
            yield dict(line=name,left=lword[0],right=rword[0],ZL_left=lword[3],
                       ZL_right=rword[3],pair=g[1]+'|'+r[1],ZL_cut=kind,
                       both_exact=int(agree),x=x,h=h,y0=round(y-h/2),y1=round(y+h/2),
                       box_gap=boxgap,blank_from=a,blank_to=b,px=width,
                       px45=project(x,y,h,delta=45)[0],px75=project(x,y,h,delta=75)[0],
                       px_half=project(x,y,h,.5)[0],px_wide=project(x,y,h,1.5)[0])

def save(name,rows):
    with (HERE/name).open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

rows=list(generate())
focus=[r for r in rows if r['line'] in target and r['ZL_cut']!='inside']
for r in focus:
    src=readings[r['line']]['ZL']
    assert r['ZL_left'] + (',' if r['ZL_cut']=='comma' else '.') + r['ZL_right'] in src
# The initial dar|sheor of .23 has T2 for its right glyph.
assert len(focus)==35
assert {r['left'] for r in focus} == {
    f'f84r.{line}.w{i}' for line,n in [(22,13),(23,14),(24,12)]
    for i in range(1,n) if (line,i)!=(23,1)}
save('gaps.tsv',rows)
save('focus.tsv',focus)
summary=[]
for section in ('inside','comma','dot'):
    control=[r for r in rows if r['line'] not in target and r['ZL_cut']==section and
             (section=='comma' or r['both_exact'])]
    for key in ('px','px45','px75','px_half','px_wide'):
        values=[r[key] for r in control if r[key]!='']
        qs=[10,25,50,75,90]
        summary.append(dict(section=section,measure=key,n=len(values),
                            **{f'p{q}':round(z,2) for q,z in zip(qs,np.percentile(values,qs))}))
save('control.tsv',summary)

# Post hoc check for the descending stroke from f84r.21.w5 above ol|shedy.
# At P75 - 45, follow all dark pixels 8-connected to a point on that y.
x,y,h = 917,1382.5,19
assert (focus[3]['x'],focus[3]['y0'],focus[3]['y1']) == (x,1373,1392)
limit=np.percentile(scan[1354:1411,841:993],75)-45
seed=(923,1341)
assert scan[seed[1],seed[0]]<limit
component={seed}
stack=[seed]
while stack:
    a,b=stack.pop()
    for i in range(a-1,a+2):
        for j in range(b-1,b+2):
            if (i,j) not in component and 880<=i<=951 and 1300<=j<=1400 and scan[j,i]<limit:
                component.add((i,j))
                stack.append((i,j))
xs,ys=zip(*component)
assert min(xs)>880 and max(xs)<951 and min(ys)>1300 and max(ys)<1400
test=[]
for height in (1,.5,1.5):
    for delta in (45,60,75):
        raw=project(x,y,h,height,delta)[0]
        width,a,b=project(x,y,h,height,delta,component)
        test.append(dict(height=height,delta=delta,component_px=len(component),
                         x_min=min(xs),x_max=max(xs),y_min=min(ys),y_max=max(ys),
                         raw=raw,blank_from=a,blank_to=b,without_upper_y=width))
save('overlap.tsv',test)
print(len(rows),'pairs,', len(focus),'target boundaries')
