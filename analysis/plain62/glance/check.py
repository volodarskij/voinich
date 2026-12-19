from pathlib import Path
import numpy as np
from PIL import Image
import sys, zipfile, json, csv, statistics as st
B=Path(__file__).resolve().parent
A=B.parents[1]
sys.path.insert(0,str(A/'stage38'))
sys.dont_write_bytecode=True
import iv
portable='--portable' in sys.argv
cache={}
if portable:
    with (B/'saved.tsv').open() as f:
        for g in list(csv.reader(f,delimiter='\t'))[1:]:
            cache.setdefault(tuple(g[:5]),[]).append([int(x) if x else None for x in g[5:]])
Z={r.name:r for r in iv.read()}
def save(n,h,r):
 with (B/n).open('w') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(h.split());w.writerows(r)
letters=[]; gaps=[]; target='f111r.13.w11'; edge='f111r.13.w14'
with zipfile.ZipFile(A/'stage30/refs/explorer.zip') as z:
 for name in sorted(z.namelist()):
    if not name.startswith('data/v1/folio/') or not name.endswith('.json'):continue
    f=json.loads(z.read(name))
    if str(f['hand'])!='3':continue
    path=A/'stage38/cache'/(f['folio']+'.jpg')
    img=None
    if path.exists() and (not portable or f["folio"]=="f111r"):
        im=Image.open(path)
        if im.size==(f['width'],f['height']):img=np.asarray(im.convert('L'),dtype=float)
    words=f['words']
    for i,(l,r) in enumerate(zip(f['glyphs'],f['glyphs'][1:])):
        if not l[2] or not r[2] or l[3] not in ('T1','TA') or r[3] not in ('T1','TA'):continue
        u,v=words[l[0]],words[r[0]]
        if u[1]!=v[1] or f['lines'][u[1]][1]!='P':continue
        loc,k=u[0].rsplit('.w',1); k=int(k)-1; row=Z.get(loc)
        if row is None or k>=len(row.words) or row.words[k]!=u[3]:continue
        x,y,X,Y=l[2]
        if (l[1],r[1])==('o','d'):
            if u==v:cut='within'
            elif k<len(row.cuts) and row.cuts[k] in '.,' and row.words[k+1]==v[3]:cut=row.cuts[k]
            else:continue
            bars=[]
            if img is not None:
                z0,y0,z1,y1=r[2]
                patch=img[y:Y,x:z1]
                for a in [.35,.45,.55]:
                    dark,light=np.percentile(patch,[5,90])
                    ink=(patch<light-(light-dark)*a).sum(0)>=2
                    left=np.where(ink[:X-x])[0];right=np.where(ink[z0-x:])[0]
                    bars.append(z0-x+int(right[0])-int(left[-1])-1 if len(left)*len(right) else None)
            else:bars=[None]*3
            key=[u[0],u[3],v[3],cut,r[2][0]-X]
            if portable and f["folio"]!='f111r':bars=cache[tuple(map(str,key))].pop(0)
            gaps.append([*key,*bars])
        if f['folio']!='f111r' or l[1] not in ('a','o'):continue
        if u[0]!=target and u[3]!=u[4]:continue
        lead=i==0 or f['glyphs'][i-1][0]!=l[0]
        if u[0]==target and not lead:continue
        before=r[1]=='r' and u==v
        # Contrast normalization and shape without nearby signs.
        p=img[y:Y,x:X]
        dark,light=np.percentile(p,[5,90]); t=np.clip((light-p)/(light-dark),0,1)
        vec=np.asarray(Image.fromarray(t.astype('f')).resize((18,18),Image.Resampling.BILINEAR)).flatten()
        letters.append([u[0],u[3],l[1],lead,before,x,y,X,Y,vec])
if not portable:save('saved.tsv','word left right cut gap p35 p45 p55',[r for r in gaps if not r[0].startswith('f111r.')])
save('gaps.tsv','word left right cut gap p35 p45 p55',gaps)
rows=[]
for j in range(4,8):
    th=next(g[j] for g in gaps if g[0]==edge)
    for cut in ['within',',','.']:
        arr=[g[j] for g in gaps if g[3]==cut and g[0]!=edge and g[j]!=None]
        rows.append([j,th,cut,len(arr),*np.percentile(arr,[10,25,50,75,90]),sum(v<=th for v in arr),sum(abs(v-th)<=2 for v in arr)])
save('distance.tsv','metric target class n p10 p25 p50 p75 p90 le_target near2',rows)
sel=next(i for i,r in enumerate(letters) if r[0]==target)
x=np.array([r[-1] for r in letters]); lab=np.array([r[2] for r in letters])
ret=[]; detail=[]
for mode in ['initial_r','all_r','all','initial_r_plus13','all_r_plus13','all_plus13']:
 scope=mode.replace('_plus13','')
 indexes=[i for i,r in enumerate(letters) if (scope=='all' or r[4]) and (scope!='initial_r' or r[3]) and (mode!=scope or i==sel or not r[0].startswith('f111r.13.'))]
 for i in indexes:
    ds=[]
    for c in 'ao':
        ref=[j for j in indexes if j!=i and j!=sel and lab[j]==c]
        if not ref:raise ValueError()
        d=np.mean((x[ref]-x[i])**2,axis=1); best=np.argsort(d)[:3]
        ds.append([np.mean((x[ref].mean(axis=0)-x[i])**2),np.mean(d[best])])
        if i==sel:print(mode,c,[letters[ref[k]][0] for k in best])
    for m in [0,1]:
        detail.append([mode,m,i,letters[i][0],lab[i] if i!=sel else '?',*np.array(ds)[:,m],'ao'[int(ds[1][m]<ds[0][m])]])
 for m in [0,1]:
    hits=[r for r in detail if r[0]==mode and r[1]==m]
    which=next(r for r in hits if r[2]==sel)
    ret.append([mode,m,*which[5:],*[count for c in 'ao' for count in (sum(r[4]==c for r in hits),sum(r[4]==c==r[-1] for r in hits))]])
save('shape.tsv','sample model mse_a mse_o prediction n_a right_a n_o right_o',ret)
save('detail.tsv','sample model index word reference dist_a dist_o guess',detail)
save('letters.tsv','word text eva lead pre_r x y X Y',[r[:-1] for r in letters])
