"""Recompute the fits from angles only, using no external packages."""
from pathlib import Path
from statistics import pstdev
from collections import Counter
import csv,math,hashlib
H=Path(__file__).resolve().parent
def read(n):
    with (H/(n+'.tsv')).open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))
def refit(data,line,stars):
    q=[j*360/17 if not line else 20*(j+(j+13>line)+.5*(j+13==line)) for j in range(17)]
    if stars:q=[(a+b)/2 for a,b in zip(q,q[1:]+[360+q[0]])]
    v=[(a-290-b+180)%360-180 for a,b in zip(data,q)]
    return pstdev(v)
def check():
    for line in (H/'plan.sha256').read_text().splitlines():
        dig,name=line.split(None,1)
        assert hashlib.sha256((H/name).read_bytes()).hexdigest()==dig,name
    assert len(read('loci'))==41 and len(read('pointers'))==90 and len(read('r3_all'))==106
    pts=read('little');counts=[9,7,9,12,8,11,11,8,9,8,10,12]
    assert len(pts)==sum(counts)==114 and Counter(int(r['wedge']) for r in pts)==dict(enumerate(counts,1))
    assert [(r['wedge'],r['n']) for r in pts if r['note']=='1']==[('5','3')]
    field=read('restricted_fit')
    assert len(field)==48 and all(.666<float(r['corr'])<.762 for r in field)
    a=read('large');assert Counter(r['image'] for r in a)=={'194':21,'195':39}
    assert [sum(r['image']=='194' and int(r['slot'])==i for r in a) for i in range(1,13)]==[1,1,1]+[2]*9
    assert [r['line'] for r in read('sun')]==[str(j) for j in range(13,20)]+[str(j) for j in range(19,30)]
    assert len(read('rays'))==17
    assert len(read('aligned'))==33*12
    assert all(int(r['ray'])==int(r['label'])+(13 if int(r['label'])<=6 else 15) for r in read('aligned'))
    a=read('space_ranks')
    assert [(r['n'],r['ordered'],r['exact']) for r in a[:2]]==[('15','15','15'),('7290','7290','2828')]
    cl=[r for r in read('cluster') if 3.5<=float(r['split'])<=13.5]
    assert len(cl)==126 and all(r['groups']=='17' and r['pair_errors']=='0' for r in cl)
    assert [r['winner'] for r in read('identify') if r['harmonics']=='0']==['19']*15
    assert [r['best'] for r in read('star_best') if r['geometry']!='5' and r['model']=='merge']==['19']*15
    for use_stars,source,mode,ds,labels in [
        (False,'errors','point','merge',('inner','outer','middle')),
        (True,'star_slots','sample','star_fit',('inner','outer','mean'))]:
        for label in labels:
            a=[float(r['theta']) for r in read(source) if r[mode]==label];assert len(a)==17
            results=[r for r in read(ds) if r['geometry']=='0' and r[mode]==label and
                     (r['model'] in ('17','merge') if use_stars else (r['scheme'] in ('17','merge') and r['harmonics']=='0'))]
            assert len(results)==18
            for r in results:
                line=int(r['line'] if use_stars else r['at'])
                assert abs(float(r['rmse'])-refit(a,line,use_stars))<.000002
    raw=[r for r in read('star_best') if r['geometry']=='5' and r['model']=='merge' and r['sample']=='mean']
    assert len(raw)==1 and raw[0]['best']=='20'
    for k in ['ZL','IT']:
        q=[r for r in read('p_radial') if r['edition']==k]
        assert len(q)==142
        assert {r['locus'] for r in q if r['prefix']=='pchod'}=={r['locus'] for r in q if r['p_or_f']=='1'}=={'f67v1.19','f68r3.7'}
    assert Counter(int(r['block']) for r in read('dense'))=={1:16,2:18,3:14,4:11}
    assert len(read('sparse'))==11
    z=[r for r in read('r3_all') if r['locus']=='f68r3.1']
    assert [r['normalized'] for r in z[17:20]]==['oteeody','dascheedy','oteeody']
    assert int(z[19]['y0'])>int(z[17]['y1'])
    assert len(read('r3_tests'))==30 and all(float(r['regular'])<float(r['minimum']) and int(r['rank'])>1 for r in read('r3_tests'))
    print('Neighbouring wheels OK: 114 small stars, 39 between rays, 59 in groups, 108 fits reconstructed')
if __name__=='__main__':check()
