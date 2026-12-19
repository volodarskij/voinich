"""Independent short checks of the reported results. Python standard library only."""
import sys,hashlib,itertools,collections,math,base64,json,re
from pathlib import Path
from make_dial import rows,H,read,B,ROOT
def approx(a,b,d=2.1e-6):assert abs(float(a)-float(b))<d,(a,b)
def select(t,**kv):
    return [v for v in rows(t) if all(v[k]==str(x) for k,x in kv.items())]
def one(t,**kv):
    a=select(t,**kv)
    assert len(a)==1,(t,kv,len(a))
    return a[0]
def inputs():
    for line in (H/'plan.sha256').read_text().splitlines():
        h,f=line.split('  ');assert hashlib.sha256((H/f).read_bytes()).hexdigest()==h,f
    marks=rows('marks')
    assert [int(r['number']) for r in marks]==sorted(set(range(1,21))-{12,16,18})
    assert [(z['folio'],z['expansion']) for z in marks[:7:2]]==[('f8v','primus'),('f24v','tertius'),('f40v','quintus'),('f56v','septimus')]
    assert len(rows('claims'))==5
    photos={int(r['image']):r for r in read('images.tsv')}
    for z in marks+rows('pointers'):
        photo=int(z['image'])
        p=photos[photo if photo>1006000 else photo+1006000]
        for k,b in [('x','width'),('y','height')]:
            assert 0<float(z[k])<float(p[b]),z
            if 'x0' in z:assert 0<=int(z[k+'0'])<=int(z[k])<=int(z[k+'1'])<int(p[b])
    refs={(z['locus'],int(z['group'])) for z in rows('pointers')}
    assert len(refs)==117 and {('f66r.'+str(i),1) for i in range(16,50)}<=refs
    assert {('f57v.3',i) for i in range(1,69)}<=refs
    for page,n,pts,hits in [('f1',25,148,86),('f66',7,2173,363)]:
        z=one('local_summary',page=page,radius=650)
        assert int(z['N'])==n and int(z['controls'])==664 and float(z['ncc'])>float(z['control_max'])
        v=one('shaped',page=page,cut=155,gap=12,mass=30,span=12,radius=12)
        assert int(v['points'])==pts and int(v['hits'])==0 and float(v['min_d'])>12
        z=one('shaped',page=page,cut=175,gap=8,mass=16,span=8,radius=12)
        assert int(z['hits'])==hits
    for z in rows('residual57'):
        approx(float(z['verso'])-float(z['predicted']),z['residual'],5e-6)
def periods():
    z=next(v for v in read('reading.tsv') if v['locus']=='f57v.3')
    other={r['source']:r['text'] for r in read('historical.tsv') if r['locus']=='f57v.3' and r['source']!='H'}
    def clean(t):return not set(t)&set('?,[]*')
    for src,text in ({k:z[k] for k in ('ZL','IT')}|other).items():
        g=text.replace(' / ',' ').split()
        assert len(g) in (67,68,69)
        for k in ('line','circle'):
            a=[r for r in rows('period_all') if r['mode']==k and r['source']==src]
            assert len(a)==len(g)//2
            for s,row in enumerate(a,1):
                rot=g[s:]+(g[:s] if k=='circle' else [])
                p=[x==y for x,y in zip(g,rot) if clean(x) and clean(y)]
                assert tuple(map(int,(row['clear'],row['equal'])))==(len(p),sum(p))
            mx=max(int(v['equal']) for v in a)
            assert [v['shift'] for v in a if int(v['equal'])==mx]==['17']
    mask=select('hidden',source='ZL')
    assert [i+1 for i,r in enumerate(mask) if r['result']=='mismatch']==[9,16,26,43,60]
    assert [i+1 for i,r in enumerate(mask) if r['result']=='unclear']==[3]
    assert sum(r['result']=='match' for r in mask)==62
    for j in range(68):
        c=collections.Counter(r['symbol'] for i,r in enumerate(mask) if i!=j and (i-j)%17==0 and clean(r['symbol']))
        k,n=c.most_common(1)[0]
        assert n>=2 and k==mask[j]['predicted']
    for floor in (12,15,18,21,24):
        p=select('photo_period',floor=floor)
        assert [int(r['lag']) for r in sorted(p,key=lambda a:-float(a['similarity']))[:2]]==[34,17]
    a=select('photo_match',floor=18);assert len(a)==204 and sum(int(r['hit']) for r in a)==122
    a=select('frequency',rank=1,cycles=4);assert len(a)==14 and all(r['band']=='3' for r in a)
    assert sum(r['count']=='68' for r in rows('segment'))==3
    assert sum(r['best']=='17' for r in rows('segment'))==6
    v=one('angular_control',mode='projected',floor=18,minimum=4,gap=12)
    assert (v['n'],v['lag'],v['ge'],v['trials'])==('59','14','16','9999')
def rulers():
    boxes=rows('boxes57');assert len(boxes)==68
    left=[float(x['start']) for x in boxes];right=[float(x['end']) for x in boxes]
    openings=[(left[(i+1)%68]-x+180)%360-180 for i,x in enumerate(right)]
    for v,z in zip(openings,rows('openings')):approx(z['degrees'],v)
    assert openings.index(max(openings))==67 and sorted(openings)[-2]<3.62
    approx(openings[67],8.409713)
    approx(right[58]-left[48],43.326111)
    approx(one('scale',method='free_double',measure='pair')['minimax'],(50-right[58]+left[48])/2)
    assert len(rows('scale'))==444
    for z in select('scale',measure='pair'):
        if z['method'].startswith('free'):continue
        pos=int(z['position']);ix=0;interval=[]
        step=360/(72 if pos else 68)
        for i,(l,r) in enumerate(zip(left,right)):
            l=(l-left[0])%360+left[0];r=(r-left[0])%360+left[0]
            for j in range(2 if i%17+1==pos else 1):
                if not j or z['method']=='double':
                    interval.append((l-ix*step,r-ix*step))
                ix+=1
        assert len(interval)==int(z['N'])
        # Compare all two-row inequalities instead of fitting the phase.
        eps=max([0]+[(a-d)/2 for a,b in interval for c,d in interval])
        approx(eps,z['minimax'])
        for slack,key in ((0,'exact'),(step/4,'quarter')):
            pts=[x for ab in interval for x in (ab[0]-slack,ab[1]+slack)]
            best=max(sum(a-slack-1e-8<=x<=b+slack+1e-8 for a,b in interval) for x in pts)
            assert best==int(z[key]),z
    r=rows('scale_controls');assert len(r)==1000
    assert all(int(x[k])==(float(x['amplitude'])<1) for x in r if float(x['amplitude'])!=.5 for k in ('fixed_accept','free_accept'))
def classifier():
    assert not any(r['page']=='f57v' for r in rows('tokens'))
    a=rows('local_km');assert len(a)==8 and all(x['all']==x['inner']==x['ZL'] for x in a)
    for k,target in [('km',8),('kmfpt',11)]:
        a=select('net_'+k+'_outputs',model='mean')
        ring=[x for x in a if x['name'].startswith('f57v.3.') and x['ZL'] in k]
        assert sum(x['ZL']==x['prediction'] for x in ring)==target
    m=one('net_km_outputs',model='mean',name='f57v.5.5')
    assert m['ZL']=='m' and m['prediction']=='k'
    for k,n,b in [('k',1477,1476),('m',198,196)]:
        m=one('net_km_controls',model='mean',reference=k)
        assert (int(m['n_test']),int(m['right']))==(n,b)
def portable():
    html=(ROOT/'Кольцо_57.html').read_text()
    m=re.search(r'<script type="application/json" id="data">(.*?)</script>',html)
    d=json.loads(m[1])
    photos={int(r['image']):r['sha256'] for r in read('images.tsv')}
    assert len(d['photos'])==5 and len(d['cards'])==68 and len(d['cols'])==34
    for k,v in d['photos'].items():
        assert hashlib.sha256(base64.b64decode(v[3],validate=True)).hexdigest()==photos[1006000+int(k)]
    for x in ('css','js'):assert (H/('dial.'+x)).read_text() in html
if __name__=='__main__':
    for fn in (inputs,periods,rulers,classifier,portable):
        fn();print('OK',fn.__name__)
