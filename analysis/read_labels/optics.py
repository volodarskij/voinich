"""Measure ink-free columns on original files. No images are written."""
from collections import defaultdict, Counter
from hashlib import sha256
from pathlib import Path
import zipfile
import numpy as np
from PIL import Image
from common import group, read, write, HERE, META, sheet
from breaks import tests, used, known
from inventory import NATIVE, ARCHIVE, folio, machines, separate
from order import win

def observe(im,a,b):
    if a[3]!='T1' or b[3]!='T1' or not a[2] or not b[2]:return
    x,y,r,t=a[2]
    u,v,j,k=b[2]
    l,h=(x+r)//2,(u+j)//2
    low,high=min(y,v),max(t,k)
    if min(x,u,low)<0 or high>im.shape[0] or max(r,j)>im.shape[1]:return
    if not 5<=h-l<=160 or j<=x or high<=low:return
    q=im[low:high,x:j]
    if q.size<1:return
    hist=np.cumsum(np.bincount(q.ravel(),minlength=256))
    p5,p85=map(int,np.searchsorted(hist,np.array([.05,.85])*q.size))
    if p85-p5<30:return
    columns=im[low:high,l:h].min(axis=0)
    def blank(frac):
        blocked=np.flatnonzero(columns <= (p5+(p85-p5)*frac))
        return int(np.diff(np.r_[-1,blocked,len(columns)]).max()-1)
    return [blank(.5),blank(.4),blank(.6),u-r,x,low,j,high,l,h,p5,p85]

def scan_path(page):
    name=page+'.jpg'
    choices=[NATIVE/name,HERE.parent/'stage34/hand/cache'/name]
    return next((p for p in choices if p.exists()),None)

def scan(z,cs):
    views=['P0_exact','P0_local']
    aligns={(c.kind,c.name,c.ix):c.splits for c in cs if c.kind in views}
    targets={(c.name,c.ix) for c in cs if c.kind in views and c.splits}
    active={c.page for c in cs if c.kind in views and c.splits}
    results=[];pics=[]
    with zipfile.ZipFile(ARCHIVE) as ar:
        for page,g in group([r for r in z if used(r)],lambda r:r.p).items():
            if page not in active:continue
            path=scan_path(page)
            if path is None:continue
            f=folio(ar,page)
            with Image.open(path) as src:
                assert src.size==(f['width'],f['height'])
                im=np.asarray(src.getchannel('G'))
            machine=machines(f)
            origin='38' if path.parent==NATIVE else '34'
            pics.append([page,origin,str(path.relative_to(HERE.parent)),f['service']+'/full/full/0/default.jpg',sha256(path.read_bytes()).hexdigest()])
            for r in g:
                prev=None
                for d,w in enumerate(r.words):
                    idx=d+1
                    letters=machine(r.name,w,idx) if known(r,d) else None
                    if not letters:
                        prev=None;continue
                    def store(k,a,b,across):
                        who=['','','']
                        for h,v in enumerate(views):
                            here=aligns.get((v,r.name,idx))
                            if across:
                                if here==() and aligns.get((v,r.name,idx-1))==():who[h]='dot'
                            elif here==():who[h]='inside'
                            elif here==(k,):who[h]='disputed'
                        if across:who[-1]='dot'
                        elif (r.name,idx) not in targets:who[-1]='inside'
                        if not any(who):return
                        gaps=observe(im,a,b)
                        if gaps:
                            results.append([r.q,page,r.name,idx,w,k,a[1],b[1],origin,*who,*gaps])
                    if prev:store(0,prev,letters[0],True)
                    for k,a,b in separate(letters):store(k,a,b,False)
                    prev=letters[-1]
    write('ink_sources.tsv','page source file url sha256',pics)
    write('ink.tsv','quire page id n word cut last first source P0_exact P0_local ZL mid loose strict edge x y x2 y2 from to p05 p85',results)
    return results

def compare(data,criterion,bank,area,method,src,all_cases):
    use=[r for r in data if src=='all' or r[8]=='38']
    def key(r):return r[area],r[6],r[7]
    tag=['exact','local','ZL'][criterion-9]+'_'+('ZL' if bank==11 else 'agreed')
    area_name=['quire','panel'][area]
    which=['mid','loose','strict','edge'][method-12]
    targets=[r for r in use if r[criterion]=='disputed']
    pool=group(use,lambda r:(key(r),r[bank]))
    out=[]
    for status in ('inside','dot'):
        effects=[]
        for r in targets:
            matches=pool.get((key(r),status),[])
            if not matches:continue
            values=[a[method] for a in matches]
            baseline=float(np.median(values))
            delta=r[method]-baseline
            effects.append((r[method],baseline,delta))
            if method==12 and src=='all':
                all_cases.append([tag,area_name,status,r[2],r[3],r[4],r[5],r[6],r[7],r[method],len(matches),baseline,delta])
        if effects:
            nums=np.array(effects)
            wins,losses,ties=sum(nums[:,2]>0),sum(nums[:,2]<0),sum(nums[:,2]==0)
            out.append([tag,area_name,which,src,status,len(targets),len(effects),wins,losses,ties,
                        *np.median(nums,axis=0),*np.mean(nums,axis=0)])
    return out

def main():
    z=read('ZL')
    cases=tests(z,{r.name:r for r in read('IT')})
    ink=scan(z,cases)
    all_cases=[];report=[]
    for c in [9,10]:
        for bank in [c,11]:
            for area in [1,0]:
                for method in [12,13,14,15]:
                    for src in ['all','38']:
                        report+=compare(ink,c,bank,area,method,src,all_cases)
    write('ink_compare.tsv','set area measure files control targets matched wider narrower ties target_median control_median median_diff target_mean control_mean mean_diff',report)
    write('ink_cases.tsv','set area control id n word split end start blank matches median diff',all_cases)

if __name__=='__main__':main()
