"""Combine the frozen card annotations, exposed locations and second pass.

The author saw the pilot photos before shuffling, so this is not evaluation
by an independent paleographer. Repeated windows can cover the same object.
"""
from order import *
import csv
NOTES={
14:('f85r2.5','В конце olkar один r распался на две детали.'),
18:('f8v.13','В конце kchor бледный верх у r. То же место, что на карточке 38.'),
27:('f67v2.3','Рядом с sair видны две части o и конец r в cor.'),
29:('f3v.9','У r в chor бледная верхняя дуга.'),
30:('f45v.2','Зеркально показанный конец chor.'),
38:('f8v.13','Зеркальное повторение карточки 18.'),
50:('f116r.29','Конечные знаки в ory.'),
56:('f90r2.2','Стык в saiin.'),
79:('f4v.14','Части chy и key на разных местах строки.'),
80:('fRos','Часть орнамента у края полосы.'),
88:('fRos','Ещё одна часть орнамента у полосы.'),
112:('f100r.13','Часть группы [r:s]orarydaiin.'),
139:('f72v3.1','Штрих красной надписи на зодиаке.'),
140:('f89r1.19','В конце sheyr видна верхняя дуга r.'),
147:('f67r2','Орнамент внешнего ободка.'),
161:('f81r','Обрезанные штрихи на самом краю кадра, у соседнего листа.'),
183:('f90v1','След в области сгиба.')}
def judgments():
    labels=[]
    with (H/'annotations.csv').open() as f:
        for r in csv.DictReader(f):
            assert int(r['first'])==len(labels)+1
            labels.extend(r['judgments'].split())
    items=rows('slots');assert len(items)==len(labels)
    ranks=defaultdict(list)
    for r in rows('review'):ranks[r['id']].append(r)
    allrows=[];summary=[]
    for i,(r,j) in enumerate(zip(items,labels),1):
        assert i==int(r['id'])
        pilot=int(r['pilot'])
        label='pilot' if pilot else 'other'
        decision='match' if j=='p' else 'review' if j=='m' else 'reject'
        note=NOTES.get(i,('',''))
        assert (i in NOTES)==(not pilot and j=='m')
        marks=sorted(ranks[str(i)],key=lambda r:(r['group'],int(r['rank'])))
        rank=' '.join(s['group']+'.'+s['rank'] for s in marks)
        score=max(float(s['score']) for s in marks)
        allrows.append([i,label,decision,j,rank,score,r['page'],r['mirror'],r['kind'],round(float(r['cx']),2),round(float(r['cy']),2),round(float(r['clockwise']),2),round(float(r['span']),2),*note])
    table('judgments','id source decision initial rank best page mirror kind x y angle width address note',allrows)
    for source in ('pilot','other'):
        group=[r for r in allrows if r[1]==source]
        for kind in ('all','D','R','Q','Y'):
            sub=[r for r in group if kind in ('all',r[8])]
            summary.append([source,kind,len(sub),*[sum(r[2]==v for r in sub) for v in ('match','review','reject')],len({r[6] for r in sub})])
    table('decisions','source kind n match review reject photos',summary)
def hooks():
    keys='page x y angle score u h rx ry d1 d2 d3 d4 d5'.split()
    raw=[r for r in rows('hook2') if r['family']=='full' and r['method']=='min' and r['dx']==r['dy']=='0']
    corrected=next(r for r in rows('correction') if r['family']=='full' and r['method']=='min' and r['dx']==r['dy']=='0')
    lines=[];summary=[]
    q=rows('hook2_summary')
    for n,r in enumerate(raw,1):
        assert int(r['id'])==n
        typ='ring_Y' if n in (3,6,9,12) else 'ring_r' if n<=12 else 'extra' if n==13 else 'column' if n<16 else 'local_r' if n==16 else 'candidate_r' if n<=20 else 'test_r'
        assert r['score']==q[n-1]['full_min_center']
        lines.append([n,typ,r['name'],*[r[k] for k in keys],q[n-1]['full_min_low'],q[n-1]['full_min_high'],q[n-1]['full_second_center'],q[n-1]['short_min_center'],corrected['score'] if n==29 else ''])
    table('arcs','id kind locus '+' '.join(keys)+' min_shift max_shift second compact revised',lines)
    target=lines[13]
    for label,col in [('main',7),('second',19),('compact',20)]:
        for label2,ids in [('visible_r',[0,1,3,4,6,7,9,10,15]),('ring_Y',[2,5,8,11]),('test_r',list(range(20,61)))]:
            v=[float(lines[i][col]) for i in ids]
            limit=float(target[col])
            summary.append([label,label2,round(limit,6),len(v),min(v),max(v),sum(x>limit for x in v),' '.join(str(i+1) for i,x in zip(ids,v) if x<=limit)])
    table('arc_counts','version sample target n min max above other',summary)
if __name__=='__main__':judgments();hooks()
