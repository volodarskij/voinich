"""Recount all primary scores directly from predicted order, and check the cards."""
from length import read
from experiment import *
from itertools import product
from math import isclose

def recount():
    pred=read(OUT/'predictions.tsv')
    todo=[z for z in read(OUT/'test.tsv') if z['side'] in ('L','R')]
    assert len(todo)==16
    for z in todo:
        groups=defaultdict(list)
        for t in pred:
            if any(z[k]!=t[k] for k in ('book','op','side')):continue
            groups[t['p'],t['key']].append(t)
        assert len(groups)==int(z['cells'])
        num=den=0
        for g in groups.values():
            a,b=[[float(t['score']) for t in g if t['val']==v] for v in ['1','0']]
            assert a and b
            for u,v in product(a,b):
                num+=((u>v)+.5*(u==v))/len(g)
                den+=1/len(g)
        assert isclose(float(z['accuracy']),num/den,abs_tol=5.1e-7)
    print('16 matched comparisons recounted')
    zl={r.name:r for r in iv.read('ZL') if r.kind.startswith('P')}
    cards=read(OUT/'cards.tsv')
    assert len(cards)==328
    for t in cards:
        assert t['sh'][2:]==t['ch'][2:] and t['sh'][:2]=='sh' and t['ch'][:2]=='ch'
        assert (t['shNext'].startswith('q')==t['chNext'].startswith('q'))
        for typ,name in [('sh','here'),('ch','there')]:
            row,j=t[name].split(' · ');j=int(j)-1
            assert zl[row].words[j:j+2]==[t[typ],t[typ+'Next']]
            assert zl[row].p==t['page']
        assert len(t['shNext'])-len(t['chNext'])==int(t['delta'])
    assert Counter(int(r['delta'])>0 for r in cards)[True]==149
    assert len(read(OUT/'four.tsv'))==21
    assert (B/'pen.html').read_text().count('"shNext"')==245
    for t in read(OUT/'view.tsv'):
        r=zl['f76r.'+t['row']];i=int(t['j'])-1
        assert t['txt'].split()==r.words[i:i+1+int(t['mode'])]
    print('328 pairs, 245 questions, 8 image windows checked')
if __name__=='__main__':recount()
