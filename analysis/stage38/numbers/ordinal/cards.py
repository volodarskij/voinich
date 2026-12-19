from pathlib import Path
import math,sys,random,re,subprocess
import numpy as np
from PIL import Image
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]))
from source import fol,write,FILES,url
from collections import defaultdict

def rings():
    groups=defaultdict(list)
    for line in FILES['ZL'].read_text().splitlines():
        m=re.match(r'^<((f7\d[rv]\d?)\.\d+),([@&])Lz>\s+<!(\d+:\d+)>',line)
        if not m:continue
        row,p,mark,clock=m.groups()
        if mark=='@': ring=row
        if ring in {'f72r2.1','f73r.1','f73v.1'}:continue
        groups[ring].append((p,row,clock))
        if row=='f72r2.19':groups[ring].append((p,'empty',''))
    return groups

def layout(f,row):
    index=next(i for i,x in enumerate(f['lines']) if x[0]==row)
    boxes=[b for w,_,b,*_ in f['glyphs'] if f['words'][w][1]==index and b]
    if len(boxes)<2:return
    b=np.array(boxes)
    mid=(b[:,:2]+b[:,2:])/2
    v=np.arange(len(b))-(len(b)-1)/2
    x,y=v@mid
    theta=math.atan2(y,x)
    R=np.array([[math.cos(theta),-math.sin(theta)],[math.sin(theta),math.cos(theta)]])
    corners=np.vstack([b[:,[i,j]] for i in [0,2] for j in [1,3]])@R
    cx,cy=((corners.min(0)+corners.max(0))/2)@R.T
    w,h=np.ptp(corners,axis=0)
    z=min(2.5,306/(w+12),110/(h+9))
    return f'<img src="scans/{f["service"].split("/")[-1]}.jpg" style="transform:translate(155px,56px) scale({z}) rotate({-theta}rad) translate({-cx}px,{-cy}px)">'
def main():
    (D/'scans').mkdir(exist_ok=True)
    records=[];cards=[];sources={}
    for ring,rows in rings().items():
        for j,(p,row,clock) in enumerate(rows,1):
            f=fol(p);src=url(p);oid=f['service'].split('/')[-1];file=D/'scans'/f'{oid}.jpg'
            if not file.exists():subprocess.run(['curl','-fsSL','--retry','2',src,'-o',str(file)],check=True)
            assert Image.open(file).size==(f['width'],f['height'])
            sources[p]=dict(folio=p,file='scans/'+file.name,url=src)
            r=dict(ring=ring,n=len(rows),pos=j,clock=clock,row=row,id='')
            records.append(r)
            if row!='empty':
                card=layout(f,row)
                if card:cards.append((r,card))
    random.Random(38383).shuffle(cards)
    print(len(records),len(cards))
    for k in range(0,len(cards),60):
        s='<style>body{display:grid;grid-template-columns:repeat(5,345px);margin:0}section{display:flex;font:16px monospace}div{width:310px;height:112px;overflow:hidden}img{transform-origin:0 0}</style>'
        for i,(r,card) in enumerate(cards[k:k+60],k+1):
            r['id']=i;s+=f'<section>{i:03d}<div>{card}</div></section>'
        (D/f'sheet{k//60}.html').write_text(s)
    write(D/'key.tsv',records);write(D/'originals.tsv',list(sources.values()))
if __name__=='__main__':main()
