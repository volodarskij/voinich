"""Offline cross-checks from saved predictions. Python 3 and NumPy only."""
from pathlib import Path
from collections import Counter
import csv, json, os, sys, itertools
import numpy as np
from subprocess import check_output
from io import StringIO

HERE=Path(__file__).resolve().parent
def readtsv(file):
    with open(file) as s:return list(csv.DictReader(s,delimiter='\t'))
def verify_scribe(e):
    folder=HERE/'scribe'/e
    rows=readtsv(folder/'positions.tsv')
    metrics=readtsv(folder/'metrics.tsv')
    x=np.load(folder/'input.npz')
    q=np.array([r['q'] for r in rows])
    y=np.array([int(r['label'])+2*int(r['task']) for r in rows])
    assert np.array_equal(y,x['y'])
    assert len(set(q))==16
    assert len({(r['task'],r['id']) for r in rows})==len(rows)
    def cost(mode):
        a=np.load(folder/(mode+'.npz'))
        p=a['v'][:,:,:6].astype(float).mean(0)
        assert np.allclose(p.sum(1),1) and not p[~x['valid'].astype(bool)].any()
        return -np.log2(p[np.arange(len(y)),y]),p.argmax(1)
    reference,_=cost('base')
    for mask in itertools.product((False,True),repeat=4):
        m=''.join(c for c,on in zip('SPAM',mask) if on) or 'base'
        loss,pred=cost(m)
        for t in ('kt','prefix'):
            a=(y<2)==(t=='kt')
            row=next(r for r in metrics if r['task']==t and r['set']=='all' and r['model']==m)
            assert int(row['n'])==a.sum()
            assert abs(float(row['bits'])-loss[a].mean())<.0000006
            assert abs(float(row['accuracy'])-100*(pred[a]==y[a]).mean())<.000501
            if m=='SPAM':
                gain=reference-loss
                values=[gain[a&(q==group)].sum() for group in sorted(set(q))]
                total=sum(values)
                signs=np.array(list(itertools.product([-1,1],repeat=16)))
                p=(abs(signs@values)>=abs(total)-1.e-9).mean()
                assert abs(float(row['p'])-p)<.0000006
    follow=readtsv(folder/'follow_SPAM.tsv')
    for mode in ('page','line','zero'):
        loss,_=cost('SPAM_'+mode)
        for a,t in [(y<2,'kt'),(y>=2,'prefix')]:
            row=next(r for r in follow if r['source']==mode and r['task']==t)
            assert abs(float(row['bits'])-loss[a].mean())<.000001
    sub=readtsv(folder/'substitution.tsv')
    for agg in [r for r in sub if r['quire']=='all']:
        part=[r for r in sub if r['task']==agg['task'] and r['quire']!='all']
        assert sum(int(x['n']) for x in part)==int(agg['n'])
        for col in ('own','foreign','gain'):
            avg=sum(int(x['n'])*float(x[col]) for x in part)/int(agg['n'])
            assert abs(avg-float(agg[col]))<.0000011
    pairs=readtsv(folder/'pairs.tsv')
    for r in pairs:
        a,b,c,d=[int(r[k])+1 for k in ('a1','a2','b1','b2')]
        assert float(r['score'])==(.5 if a*d==b*c else int(a*d>b*c))
    count=Counter(r['task'] for r in pairs)
    print(e,'16 combinations x 2 tasks, n=',len(y),'checked. Pairs',count)

def other():
    for name in ['predictions','linear','no_space']:
        source=HERE/'meta'/f'{name}.tsv'
        saved=HERE/'meta'/f'score_{name}.json'
        rescored=check_output([sys.executable,'-B',HERE/'blind/private/score.py',source])
        assert json.loads(rescored)==json.loads(saved.read_bytes())
        print(name,'180 books regraded.')
    results=check_output([sys.executable,'-B',HERE/'simulation/independent.py',HERE/'simulation/challenge.tsv'])
    assert results==(HERE/'simulation/independent.txt').read_bytes()
    answers=list(csv.DictReader(StringIO(results.decode()),delimiter='\t'))
    assert [r['id'] for r in answers if r['result']=='Семь листьев.']==['2','4']
    print('Independent reading confirmed.')
    print(check_output([sys.executable,'-B',HERE/'visual/verify.py','--boxes']).decode())
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    for e in ('ZL','IT'):verify_scribe(e)
    other()
