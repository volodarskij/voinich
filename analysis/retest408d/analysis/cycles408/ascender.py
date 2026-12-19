"""Measure surviving tall strokes at the end of f116v. Numerical profiles only."""
from core import *
import numpy as np
from itertools import product
import hashlib
S=B.parent/'stage34/samples'
bands=[1,4,6,7,15]
# key, group, x centre, y at top of a low letter. Width 78, y from -55 to -11.
boxes=[
 ('l1','tall',3144,1005),('b1','tall',3341,996),
 ('l2','tall',3193,1320),('b2','tall',3417,1316),
 ('long','tall',4102,1320),('h','tall',4318,1322),
 ('nim','low',3845,1320),('m','low',4172,1322),('pa','low',3105,1329),('gap','test',4246,1322)]
def band(b):
    meta=next(r for r in read(S/'extract.tsv') if '116v' in r['file'] and ('_%03d_F'%b) in r['file'] and r['part']=='top')
    with np.load(S/('116v_%03d.npz'%b)) as f:raw=f['top']
    assert hashlib.sha256(raw.astype('<u2').tobytes()).hexdigest()==meta['array_sha256']
    return raw.astype(float)
def block(arr,x,y):
    i=x-2440;j=y-845
    return arr[j-55:j-10,i-39:i+39].reshape(9,5,78)
def stats(p):
    avg=sum(p[:,y:y+3,x:x+76] for y,x in product(range(3),repeat=2))/9
    bg=np.quantile(p,.80,axis=(1,2))
    peak=avg.min(axis=(1,2))
    ds=(bg-peak)/bg
    return np.sort(ds)[2],ds,peak,bg
def measure():
    rows=[];trial=[];allpoints=[];sim=[];tot=[]
    for b in bands:
        raw=band(b)
        for dx,dy in product([0,-4,4],[0,-5,5]):
            values=defaultdict(list);mat={}
            for site,kind,x,y in boxes:
                x+=dx;y+=dy;p=block(raw,x,y)
                val,ds,peak,bg=stats(p)
                rows.append((b,dx,dy,site,kind,x-39,x+38,y-55,y-11,val,*ds))
                values[kind].append(val);mat[site]=(p,val)
            low=max(values['low']);high=min(values['tall']);test=values['test'][0]
            cut=(low+high)/2
            result='uncalibrated' if low>=high else 'low' if test<cut else 'tall'
            trial.append((b,dx,dy,low,high,cut,test,result,test/high))
            if dx==dy==0:
                for site in ('l1','l2'):
                    # Vary measured local contrast of a tall example. Keep the two
                    # 78-sample intervals aligned. No photos are exported.
                    src=mat[site][0]
                    target=mat['gap'][0]
                    q=np.quantile(src,.80,axis=(1,2))[:,None,None]
                    v=np.clip((q-src)/q,0,1)
                    for k in range(0,101,5):
                        score=stats(target*(1-v*k/100))[0]
                        sim.append((b,site,k,score,cut,int(score>=cut),int(low<high)))
    for b in bands:
        group=[r for r in trial if r[0]==b]
        counts=Counter(r[-2] for r in group)
        tot.append((b,*group[0][3:],counts['low'],counts['tall'],counts['uncalibrated'],*[min([k for bb,s,k,v,cut,yes,ok in sim if b==bb and s==site and ok and yes] or ['-']) for site in ('l1','l2')]))
    write('ascender_blocks.tsv','band dx dy name kind left right top bottom value '+' '.join('band'+str(i) for i in range(1,10)),rows)
    write('ascender_cases.tsv','band dx dy max_low min_high cut target result ratio',trial)
    write('ascender_inserts.tsv','band from percent value cut positive calibrated',sim)
    write('ascender_report.tsv','band max_low min_high cut target result ratio low tall overlap min_p1 min_p2',tot)
if __name__=='__main__':measure()
