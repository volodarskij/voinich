"""Read the IIIF JPEGs without modifying them. No network unless --fetch."""
import csv
import sys
from pathlib import Path
from urllib.request import urlopen
from hashlib import sha256
import numpy as np
from PIL import Image

D = Path(__file__).resolve().parent

def gap(green, left, mid, top, bottom, right, frac=.5, dy=0):
    a = green[top+dy:bottom+dy, left:right]
    ink, paper = np.percentile(a, [5,90])
    busy = np.flatnonzero((a < ink+frac*(paper-ink)).sum(axis=0)>=2)+left
    # a gap spans columns i+1, ..., j-1 (column centers at x+0.5)
    gaps = [(max(i+1-mid,mid-j,0), i+1, j) for i,j in zip(busy,busy[1:]) if j>i+1]
    d,lo,hi = min(gaps,default=(np.inf,None,None))
    if len(busy)<2 or busy[0]>=mid or busy[-1]<=mid:
        raise ValueError('missing flanking ink')
    return (int(hi-lo),int(lo),int(hi)) if d<=5 else (0,None,None)

# Visible interference in the main band, checked against the neighbouring lines.
overlap = {'f75v.10.w10':'above', 'f78v.22.w3':'below', 'f78v.23.w6':'below',
           'f84v.16.w2':'below', 'f84v.34.w2':'below'}

def measure(r):
    def coords(key):
        return list(map(int,r[key].split(',')))
    x,y,w,h = coords('region')
    path = D/r['file']
    if '--fetch' in sys.argv and not path.exists():
        path.parent.mkdir(exist_ok=True)
        with urlopen(r['url'],timeout=45) as stream:
            data = stream.read()
        assert sha256(data).hexdigest()==hashes[r['file']]
        path.write_bytes(data)
    if sha256(path.read_bytes()).hexdigest()!=hashes[r['file']]:
        raise ValueError(f'JPEG differs from reference file {path}')
    with Image.open(path) as im:
        green = np.asarray(im)[:,:,1]
    assert green.shape == (h,w)
    o,l,c = map(coords,('o','l','next'))
    height = o[3]-o[1]
    m = (c[0]+l[2])/2
    out = {k:r[k] for k in ('id','role','ZL','tiers')}
    out.update(box_gap=c[0]-l[2],x_map=m,local_x=m-x,o_h=height)
    # First band specified in plan.md. Second band added after inspecting cross-line ink.
    bands = [('',c[3]-1.2*height,c[3]+.3*height,4),
             ('n_',o[1]+.2*height,o[3]-.2*height,2)]
    for prefix,start,end,step in bands:
        top,bot = round(start),round(end)
        assert y+step <= top < bot <= y+h-step and x <= l[0] < m < c[2] <= x+w
        params = green,l[0]-x,m-x,top-y,bot-y,c[2]-x
        width,lo,hi = gap(*params)
        widths = [gap(*params,f,dy)[0] for f in (.4,.5,.6) for dy in (-step,0,step)]
        out.update({prefix+k:v for k,v in dict(px=width,min_px=min(widths),max_px=max(widths),
            unstable=int(max(widths)-min(widths)>5),rel=round(width/height,2),
            x0=lo+x if lo is not None else '',x1=hi+x if hi is not None else '',
            y0=top,y1=bot,runs=','.join(map(str,widths))).items()})
    out['review'] = overlap.get(r['id'],'unstable' if out['unstable'] else 'ok')
    return out

if __name__ == '__main__':
    hashes = {path:digest for digest,path in (s.split() for s in (D/'lines.sha256').read_text().splitlines())}
    with (D/'map.tsv').open() as f:
        rows = [measure(r) for r in csv.DictReader(f, delimiter='\t')]
    with (D/'gaps.tsv').open('w') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
