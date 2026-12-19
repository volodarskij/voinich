"""Measure blank columns between glyph centres in the same line."""
import csv, json, zipfile, itertools
from pathlib import Path
import numpy as np
from PIL import Image
B=Path(__file__).resolve().parent
A=B.parents[1]
with zipfile.ZipFile(A/'stage30/refs/explorer.zip') as arch:
    f=json.loads(arch.read('data/v1/folio/f114v.json'))
im=np.asarray(Image.open(A/'stage38/cache/f114v.jpg').convert('L'),dtype=float)
assert im.shape==(f['height'],f['width'])
rows=[]
for l,r in zip(f['glyphs'],f['glyphs'][1:]):
    a,b=f['words'][l[0]],f['words'][r[0]]
    if a[1]!=b[1] or not l[2] or not r[2]:continue
    if not {l[3],r[3]}<={'T1','TA','T1U'}:continue
    x,y,X,Y=l[2];u,v,U,V=r[2]
    i=(x+X)//2;j=(u+U)//2
    if j<=i:continue
    top,bot=max(y,v),min(Y,V)
    if bot-top<8:continue
    ink=im[top:bot,i:j]
    dark,light=np.percentile(im[top:bot,x:U],[5,90])
    blanks=[]
    for threshold in (.35,.45,.55):
        empty=((ink<light-threshold*(light-dark)).sum(0)<2)
        blanks.append(max([len(list(run)) for z,run in itertools.groupby(empty) if z]+[0]))
    typ='inside' if a==b else ('boundary' if a[6]!=b[6] else 'doubt')
    rows.append([a[0],b[0],l[1],r[1],typ,u-X,*blanks,i,j,top,bot])
def save(n,h,rr):
    with (B/n).open('w') as file:
        w=csv.writer(file,delimiter='\t',lineterminator='\n');w.writerow(h.split());w.writerows(rr)
save('pairs.tsv','left right first second class gap blank35 blank45 blank55 x0 x1 y0 y1',rows)
tar=next(r for r in rows if r[0]=='f114v.14.w9' and r[2:4]==['ch','e'])
print(tar)
out=[]
for sample,fn in [('che',lambda r:r[2:4]==['ch','e'] and r[4]=='inside'),('line14',lambda r:r[0].startswith('f114v.14.') and r[4]=='boundary'),('page',lambda r:r[4]=='boundary')]:
    rr=[r for r in rows if r!=tar and fn(r)]
    for j in range(5,9):
        a=[r[j] for r in rr]
        out.append([sample,j,tar[j],len(a),*np.percentile(a,[10,50,90]),sum(x<=tar[j] for x in a)])
save('comparison.tsv','sample index target n p10 p50 p90 le_target',out)
