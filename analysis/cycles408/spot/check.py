"""Quick consistency checks for the second search, no compiler required."""
from pick import *
from collections import Counter
import csv,hashlib
def check():
    for path in ('plan','first','second'):
        for line in (H/(path+'.sha256')).read_text().splitlines():
            dig,name=line.split()
            assert hashlib.sha256((H/name).read_bytes()).hexdigest()==dig,name
    images={int(r['image'])-1006000 for r in read('images.tsv')}-{187,192}
    m=rows('matches');a=rows('inspected');j=rows('judgments')
    assert len(images)==202 and len(m)==202*40*6
    key=lambda r:(r['mode'],r['mirror'])
    assert len(a)==170 and len(j)==241
    results=rows('limits')
    assert [int(r['ge']) for r in results]==[2,0,13,0,149,6]
    for r in results:
        mask=[q for q in m if key(q)==key(r)]
        assert set(int(q['page']) for q in mask)==images
        assert set(Counter(q['page'] for q in mask).values())=={40}
        assert max(float(q['score']) for q in mask)==float(r['top'])
        assert sum(float(q['score'])>=float(r['limit']) for q in mask)==int(r['ge'])
        v=[x for x in a if key(x)==key(r)]
        assert [x['score'] for x in v]==sorted([q['score'] for q in mask],reverse=True)[:int(r['ge'])]
        for x in v:
            c=j[int(x['card'])-1]
            assert x['mode'] in c['above'] and c['source']=='other'
            assert c['page']==x['page'] and c['decision']!='match'
    assert [r['address'] for r in [j[int(x['card'])-1] for x in a[:2]]]==['f15v.1','f32r.2']
    ratings=''.join(v['judgments'].replace(' ','') for f in ('ratings','more') for v in csv.DictReader((H/(f+'.csv')).read_text().splitlines()))
    assert ratings==''.join(t['initial'] for t in j)
    for r in j:
        if r['initial'] in 'PM':assert r['note'] and r['address']
        if r['source']=='repeat':
            r0=j[int(r['repeated'])-1]
            assert all(r[k]==r0[k] for k in ('page','x','y','kind','mirror','decision'))
    assert [r['source'] for r in j if r['confirmed']=='1']==['positive']*5
    others=[r for r in j if r['source']=='other']
    assert len(others)==223 and sum(r['duplicate']=='0' for r in others)==214
    assert len([r for r in others if r['decision']=='review'])==27
    assert len(set(q['page'] for q in others))==95
    t=rows('recovered')
    assert len(t)==128*3+240*(6+3+3)
    for r in rows('power'):
        v=[q for q in t if [q[m] for m in ['method','mode','source']]==[r[m] for m in ['method','mode','source']] and r['background'] in ('all',q['background'])]
        limit=float(next(q['limit'] for q in results if q['mode']==r['method']))
        assert len(v)==int(r['n'])
        assert sum(float(q['score'])>=limit for q in v)==int(r['passed'])
        assert sum(0<int(q['place'])<=10 for q in v)==int(r['first10'])
    assert [int(r['passed']) for r in rows('power') if r['background']=='all' and r['method']=='narrow']==[19,39,29,13,0,0,0]
    assert [int(r['in_old_list']) for r in rows('overlap')]==[0,0,0,0,4,1]
    assert [int(r['both']) for r in rows('paired') if r['level']=='all']==[6,13,15]
    print('Window search OK: 202 photos, 241 cards, 170 threshold records and 368 recovery positions')
if __name__=='__main__':check()

