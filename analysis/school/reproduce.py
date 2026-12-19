"""Recompute all school tests from local data. Run in a copy to preserve tables."""
import os
import subprocess
import sys
import csv
from pathlib import Path
from itertools import combinations
from statistics import mean
import repertoire as main

HERE=Path(__file__).resolve().parent
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',PYTHONHASHSEED='0')


def run(script, text=None):
    f=HERE/script
    proc=subprocess.run([sys.executable,'-B',f.name], cwd=f.parent,env=env,check=True,stdout=subprocess.PIPE)
    if text:
        (f.parent/text).write_bytes(proc.stdout)
    print(f.name, 'OK',flush=True)


def table(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f, delimiter='\t'))


def verify():
    # Exhaustive verification on tiny lists, independent of the hypergeometric calculation.
    w=['qokedy','qokedy','qokeee','eeee','okedy']
    for n in range(1,len(w)+1):
        sets=list(combinations(w,n))
        a,t=main.rare(w,n)
        actual=mean(len(set(sel)) for sel in sets)
        tri=mean(len({word[i:i+3] for word in sel for i in range(len(word)-2)}) for sel in sets)
        assert abs(a-actual)<1e-10 and abs(t-tri)<1e-10
    for word1,word2,key,frame in [('shedy','chedy','ch/sh','_edy'),('okaiin','otaiin','k/t','o_aiin'),
                                   ('qokeedy','qokedy','e/ee','qok_dy'),('daiin','dain','in/iin','da_n')]:
        assert main.choices([word1,word2])[key,frame]==[1,1]
    assert not main.choices(['eeedaiiin'])
    for a in range(1,8):
        for b in range(1,8):
            assert abs(main.diversity([a,b])-mean(i!=j for i,j in combinations([0]*a+[1]*b,2)))<1e-10
    hands=main.blocks('ZL')[1]
    assert len({tuple(sorted(x.items())) for x in main.layouts(hands)})==168
    for ed in main.ED:
        rows=[r for r in table('blocks.tsv') if r['edition']==ed]
        assert len(rows)==8 and all(int(r['sample'])==120 for r in rows)
        assert {r['block'] for r in sorted(rows,key=lambda x:-float(x['groups']))[:2]}=={'F1','H1'}
    assert [int(r['extreme']) for r in table('observed.tsv') if r['edition']=='ZL']==[52,76,5]
    assert [int(r['rank']) for r in table('edges.tsv') if r['right']=='f115r.13']==[6,9,6]
    assert sum(int(r['raw_pass']) and int(r['adj_pass']) for r in table('motor/h1.tsv') if '+' in r['sample'])==5
    for row in table('motor/h1.tsv'):
        if '+' in row['sample']:
            alt, = (r for r in table('optics.tsv') if r['block']=='H1' and r['mode']=='raw' and r['other']==row['other'])
            for col in ['contour','grid']:
                assert abs(float(alt[col])-float(row[col])) < 1e-6
    assert len(table('copies/ZL_chains.tsv'))==len(table('copies/IT_chains.tsv'))==0
    assert sum(int(r['detected']) for r in table('copies/injected.tsv') if r['mode']=='one')==8000
    for r in table('sequence_summary.tsv'):
        if r['hand']=='5' and r['donor']=='2':
            assert float(r['contour'])<0 and float(r['grid'])<0
    print('Checks passed')


if __name__=='__main__':
    if '--check' not in sys.argv:
        for name in ['repertoire','extra','motor/motor','motor/audit','motor/h1','boundary/boundary',
                     'boundary/followup','direction','optics','gallery','copies/check']:
            run(name+'.py')
        for s,t in [('copies','results'),('sensitivity','sensitivity'),('triples','triples'),
                    ('injections','insertion_results')]:
            run('copies/'+s+'.py',t+'.txt')
    verify()
