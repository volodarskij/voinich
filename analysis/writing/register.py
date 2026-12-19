"""Sanity checks for the coordinate projection. Optional, requires the scans.
Never treats the presence of a dark stroke as a positive glyph identification.
"""
import sys
from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
from PIL import Image
import numpy as np
from extract import ROOT,readtab,write

def image_path(base,s):
    id=s['oid']
    candidates=[base/(id+'.jpg')]
    for name in candidates:
        if name.is_file():
            with Image.open(name) as im:
                if im.size==(int(s['width']),int(s['height'])):return name
    raise FileNotFoundError(s)

def contrasts(im,g,offset=0):
    # Compare the luminance contrast within the box with shifts of it. A rough diagnostic only.
    x,y,w,h=(int(g[p]) for p in ('x','y','width','height'))
    x+=offset
    H,W=im.shape
    if x<0 or x+w>W or y<0 or y+h>H:return None
    a=im[y:y+h,x:x+w]
    return float(np.percentile(a,75)-np.percentile(a,4))
def run(base):
    sc={s['oid']:s for s in readtab('scans.tsv') if s['panels']}
    groups=defaultdict(list)
    for r in readtab('timm.tsv'):groups[r['oid']].append(r)
    checks=[]; meta=[]
    for oid,rows in sorted(groups.items()):
        s=sc[oid]
        path=image_path(base,s)
        with Image.open(path) as img:
            im=np.asarray(img.convert('L'))
        meta.append(dict(oid=oid,url=s['jpg'],sha256=sha256(path.read_bytes()).hexdigest()))
        for g in rows:
            v=contrasts(im,g)
            others=[contrasts(im,g,k) for k in [-240,-120,120,240]]
            ctr=[q for q in others if q is not None]
            checks.append(dict(annotation=g['annotation'],oid=oid,panels=s['panels'],contrast=round(v,2) if v is not None else 'OOB',shifted=round(float(np.mean(ctr)),2)))
    write("timm_check.tsv",checks);write('timm_scans.tsv',meta)
    print("out of bounds",sum(r['contrast']=='OOB' for r in checks))
    low=[r for r in checks if r['contrast']!='OOB' and r['contrast']<28]
    print("low contrast",len(low),Counter(r['panels'] for r in low).most_common(12))
    print("median contrast",np.median([r['contrast'] for r in checks if r['contrast']!='OOB']),"controls",np.median([r['shifted'] for r in checks]))
if __name__=='__main__':run(Path(sys.argv[1]))
