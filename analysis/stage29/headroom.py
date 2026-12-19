from geometry import source,load_page
from iv import read,B
import csv, numpy as np
from collections import defaultdict
from paths import save, rng
def baseline(b,x):
    a,s,x1,x2,h,cur,xm,hw,c0,c1,c2,note=b
    if cur:
        u=(x-xm)/hw
        return c0+u*c1+u*u*c2
    return a+s*x
def data():
    truth=stars_all
    file=source()
    for name in ('transfer/scored.tsv','images/lines_scored.tsv'):
        for v in csv.DictReader((B/name).open(),delimiter='\t'):
            if v.get('key',v.get('map'))=='nearest' and v.get('book','ZL')=='ZL':
                truth[v['loc']]=int(v.get('truth',v.get('star')))
    for page in sorted({l.split('.')[0] for l in truth}):
        d=load_page(file,page)
        ws={x[0]:x for x in d['words']}
        grouped=defaultdict(list)
        for wi,sign,box,tier,*_ in d['glyphs']:
            if box and tier in ('T1','TA','T1U'):
                grouped[d['words'][wi][1]].append(box)
        prev=None
        for r in [r for r in allrows if r.p==page and r.kind=='P0']:
            if prev is not None:
                for i,t in enumerate(r.words[1:-1],2):
                    v=ws.get(r.name+'.w'+str(i))
                    if not t or not v or not v[2] or v[3]!=t:continue
                    x=(v[2][0]+v[2][2])/2
                    b=d['lines'][v[1]][4]
                    if not b or not b[4]: continue
                    # Baseline less x height approximates the top of an ordinary short sign.
                    gap=baseline(b,x)-b[4]
                    above=[box[3] for box in grouped[prev] if box[0]<=x<=box[2]]
                    height=(gap-max(above))/b[4] if above else None
                    yield dict(page=page,loc=r.name,position=i,word=t,star=truth[r.name],plume=int('p' in t or 'f' in t),x=x,
                               tail=int(x>max(u[2] for u in grouped[prev])),gap=height,band=(int(np.floor(2*height)) if above else 'free'),first=int(r.words[0].startswith(tuple('ktpf'))),editor=int(r.start))
            prev=ws[r.name+'.w1'][1]
def compute(cases,subgroup,init=False):
    arr=defaultdict(list)
    for t in cases:
        arr[(t['page'],t['band'],t['first'] if init else None)].append(t)
    score=defaultdict(float)
    n=0
    for g in arr.values():
        z=[v['star'] for v in g]
        if max(z)!=min(z):n+=len(z)
        m=np.mean([r['plume'] for r in g])
        for r in g:score[r['loc']]+=r['plume']-m
    nulls={}
    totals=[]
    for page in sorted({r['page'] for r in cases}):
        locs=[r.name for r in allrows if r.p==page and r.kind=='P0'][1:]
        m=stars_all
        observed=np.array([m[l] for l in locs])
        y=np.array([score[l] for l in locs])
        nulls[page]=[np.roll(observed,j)@y for j in range(len(locs))]
        totals.append(nulls[page][0])
    rand=rng('height')
    values=sum(rand.choice(v,9999) for v in nulls.values())
    a,b=[[r['plume'] for r in cases if r['star']==z] for z in (1,0)]
    return dict(group=subgroup,init=init,star=sum(a),nstar=len(a),other=sum(b),nother=len(b),matched=n,
                excess=float(sum(totals)),sides=sum(float(x)>1.e-7 for x in totals),p=float((1+sum(values>=sum(totals)-1.e-7))/10000))
if __name__=='__main__':
    stars_all={}
    allrows=read()
    a=list(data())
    save('height_words.tsv',a)
    z=[]
    for tag,rows in [('direct',[r for r in a if r['band']!='free']),('tail',[r for r in a if r['tail']]),('between',[r for r in a if not r['tail'] and r['band']=='free']),('free',[r for r in a if r['band']=='free']),('all',a)]:
        for first in [False,True]:z.append(compute(rows,tag,first))
    save('height.tsv',z)
