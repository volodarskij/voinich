"""Verify the stored contour search without compiling native code."""
from order import rows,read,H
from collections import Counter
import hashlib,math,csv
def check():
    for line in (H/'plan.sha256').read_text().splitlines():
        dig,name=line.split()
        assert hashlib.sha256((H/name).read_bytes()).hexdigest()==dig,name
    images={int(r['image'])-1006000:r for r in read('images.tsv')}
    assert len(images)==204 and sum(int(q['width'])*int(q['height']) for q in images.values())==2428312827
    a=rows('count')
    assert set(int(r['page']) for r in a)==set(images)
    assert len(a)==len({(r['page'],r['cut']) for r in a})==204*8
    assert sum(int(r['total']) for r in a)==2935717
    zones=[r for r in rows('scope') if r['group']=='primary']
    assert [r['ge'] for r in zones]==['0','0']
    assert [r['top'] for r in zones]==['0.868257','0.869313']
    p=rows('pairs')
    for mirror in [0,1]:
        def inside(r):
            return r['mode']=='ctx' and int(r['mirror'])==mirror and r['tag'] in ('pR','pD')
        pool=[r for r in p if inside(r)]
        foreign=[r for r in pool if int(r['page']) not in (187,192)]
        assert len({r['page'] for r in foreign})==202
        assert max(float(r['score']) for r in foreign)==float(zones[mirror]['top'])
        if not mirror:
            cap=max((r for r in pool if r['page']=='192'),key=lambda x:float(x['score']))
            assert cap['score']=='0.891344' and cap['tag']=='pD'
            assert math.hypot(float(cap['x'])-337,float(cap['y'])-1801)<2
    z=rows('slots');a=rows('judgments')
    assert len(z)==len(a)==193 and [s['id'] for s in z]==[s['id'] for s in a]
    j=''.join(v['judgments'].replace(' ','') for v in csv.DictReader((H/'annotations.csv').read_text().splitlines()))
    assert j==''.join(r['initial'] for r in a)
    assert Counter((r['source'],r['decision']) for r in a)==Counter({('other','review'):17,('other','reject'):164,('pilot','match'):11,('pilot','review'):1})
    for r in a:
        if r['source']=='other' and r['decision']=='review':assert r['note'] and r['address']
    t=rows('sensitivity')
    assert len(t)==160*6
    for mode,count in zip(('full','scale','pale','reverse','mirror','zero'),(17,15,5,0,0,0)):
        v=[w for w in t if w['mode']==mode]
        assert len(v)==160 and sum(float(r['located'])>=.891344 for r in v)==count
    h=rows('arcs')
    assert len(h)==61 and len(rows('hook2'))==61*9*2*3
    assert h[13]['locus']=='f66r.38' and h[13]['score']=='5.090227'
    assert h[28]['revised']=='48.640304'
    assert [r['main'] for r in rows('turn')]==[h[28]['score'],'7.122723','4.235695',h[28]['revised']]
    assert [int(r['id']) for r in h[20:] if float(r['score'])<=float(h[13]['score'])]==[29]
    v=[r for r in rows('arc_counts') if r['sample']=='test_r']
    assert [int(r['above']) for r in v]==[40,41,38]
    print('Contour search OK: 204 photos, 193 cards, 960 tests and 61 fork samples')
if __name__=='__main__':check()
