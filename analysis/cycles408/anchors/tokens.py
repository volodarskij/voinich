"""Coordinates for T1 strokes with ZL/IT agreement outside the chart."""
import sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from optical import sample,read,write,B,product
from collections import defaultdict,Counter
import numpy as np
from PIL import Image
import zipfile,json,re
def probes():
    for row in read('anchors/frames.tsv'):
        x,y,w,a=(float(row[k]) for k in ('x','y','size','angle'))
        c=np.cos(np.deg2rad(a));s=np.sin(np.deg2rad(a))
        for dx,dy,k,da in product([0,-.08,.08],[0,-.08,.08],[1,.9,1.1],[0,-6,6]):
            yield (row['name'],dx,dy,k,da,x+(c*dx+s*dy)*w,y+(-s*dx+c*dy)*w,w*k,a+da)
def run():
    rows=[];sampled=[];targets=None
    path={r['image']:B/r['path'] for r in read('images.tsv')}
    pages=defaultdict(list)
    for r in read('pages.tsv'):pages[r['image']].append(r['page'])
    with zipfile.ZipFile(B.parent/'stage30/refs/explorer.zip') as f:
        for pic,pp in pages.items():
            items=[]
            for pg in pp:
                if pg=='f57v':continue
                d=json.loads(f.read('data/v1/folio/'+pg+'.json'))
                if str(d['hand']) not in ('1','2','3','4','5'):continue
                for j,(idx,ch,box,tier,*_) in enumerate(d['glyphs']):
                    if not box or tier!='T1' or ch not in ('k','m','f','p','t'):continue
                    word=d['words'][idx];line=d['lines'][word[1]]
                    if not word[4] or word[3]!=word[4] or line[1]!='P' or not re.fullmatch('[a-z]+',word[3]):continue
                    x,y,u,v=box;w=u-x;h=v-y
                    if h<22 or w<16 or w>115 or h>145 or w/h>=2.6 or w/h<.25:continue
                    items.append((pg,d['hand'],line[0],word[0],j,ch,w,h,(x+u)/2,(y+v)/2,(w+h)/2,0))
            if not items and 'f57v' not in pp:continue
            with Image.open(path[pic]) as photo:im=np.asarray(photo)
            if 'f57v' in pp:targets=sample(im,*zip(*(x[-4:] for x in probes())))
            if items:
                sampled.append(sample(im,*zip(*(x[-4:] for x in items))))
                rows.extend(items)
            del im
    X=np.concatenate(sampled,axis=0)
    assert len(rows)==len(X) and len(targets)==25*81
    write('anchors/tokens.tsv','page hand locus word id label width height x y size angle',rows)
    write('anchors/probes.tsv','name dx dy scale turn x y size angle',list(probes()))
    np.savez(H/'private.npz',x=X,t=targets)
    print(Counter(r[5] for r in rows),Counter(str(r[1]) for r in rows),flush=True)
if __name__=='__main__':run()
