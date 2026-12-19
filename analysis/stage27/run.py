"""Rebuild the stage 27 outputs offline. Invoke with Python 3.10+ and NumPy."""
from pathlib import Path
from subprocess import run
import sys, csv, json
base = Path(__file__).resolve().parent
def rows(name):
    with (base/name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f,delimiter='\t'))
for script in ['switch/check.py','masked/check.py','masked/restore.py','anchors/check.py','quires/check_orders.py','build_reader.py']:
    run([sys.executable,'-B',str(base/script)],cwd=base,check=True)
scores={(r['source'],r['subset']):(int(r['hits']),int(r['n'])) for r in rows('masked/prediction.tsv') if r['method']=='currier_tail'}
assert scores['ZL','all']==(9108,9716) and scores['IT','all']==(9255,9914)
assert scores['ZL','unseen']==(1451,1592) and scores['IT','unseen']==(1465,1626)
variants=rows('masked/variants.tsv')
aligned=[r for r in variants if r['IT_same_line']!='-']
assert len(variants)==36 and len(aligned)==28
assert sum(r['IT_same_line']==r['choice'] for r in aligned)==24
assert sum(r['IT_same_line']==r['first_ZL'] for r in aligned)==16
assert len(rows('masked/counterexamples.tsv'))==103
assert len(rows('switch/comparison.tsv'))==157
assert not any(int(r['opposite']) for r in rows('switch/comparison.tsv'))
obj=json.loads((base/'anchors/tests.json').read_text(encoding='utf-8'))
for mode in ['split','join']:
    k=obj[mode]['exploration']
    assert (k['n'],k['counts']['same_any'],k['counts']['reverse_first'])==(13,0,2)
    assert obj[mode]['additional']['reverse_first']==0
    assert all(x['tags']=={'P0':24,'Pt':4} for x in obj[mode]['first_page'])
assert not any(r['ZL_picture']!='-' or r['IT_picture']!='-' for r in rows('anchors/matches.tsv'))
assert (base.parents[1]/'Войнич_сверка.html').stat().st_size>1000000
primary={(r['source'],r['quire'],r['candidate']):int(r['at_least']) for r in rows('quires/summary.tsv')
         if r['variant']=='strict' and r['condition']=='primary'}
assert [primary[src,q,k] for src in ('ZL','IT') for q,k in (('13','T14'),('13','T15'),('20','T14'))]==[47,42,106,30,72,120]
assert [(int(r['AB_tail_hits']),int(r['n'])) for r in rows('masked/open.tsv') if r['subset']=='all']==[(10722,13516),(10959,13823)]
print('Stage 27 verified.')
