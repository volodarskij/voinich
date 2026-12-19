"""Cross-check the report from generated tables, with separate grouping logic."""
from collections import defaultdict
from pathlib import Path
import csv
D = Path(__file__).resolve().parent
def read(name):
    with (D/name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f,delimiter='\t'))
frames = read('frames.tsv')
for mode, expected in [('split',(17,31,11)),('join',(11,31,8))]:
    groups = []
    for ed in ('ZL','IT'):
        rows = [r for r in frames if r['weak_separator']==mode and r['edition']==ed]
        keys = set()
        for r in rows:
            assert r['sheet1']!=r['sheet2'] and r['i1']!=r['i2']
            assert 'yes' not in (r['extends_left'],r['extends_right'])
            a,b = (r['text'+s].split() for s in ('1','2'))
            assert a[0]==b[0] and a[2]==b[2]
            assert a[1].removesuffix('i'*int(r['i1'])+'n')==b[1].removesuffix('i'*int(r['i2'])+'n')
            keys.add(tuple(r[k] for k in ('line1','text1','line2','text2')))
        groups.append(keys)
    assert (len(groups[0]),len(groups[1]),len(groups[0]&groups[1]))==expected
wins = []
for edition in ('ZL','IT'):
    results = defaultdict(list)
    for row in read('leaves.tsv'):
        if (row['edition'],row['sample'],row['task'])==(edition,'first','prefix'):
            key=tuple(sorted([row['leaf'],row['partner']]))
            results[key].append(float(row['partner_gain'])-float(row['other_gain']))
    assert len(results)==34 and all(len(v)==2 for v in results.values())
    wins.append({k for k,v in results.items() if sum(v)>0})
assert [len(r) for r in wins]==[26,26] and len(wins[0]&wins[1])==25
for ed,n,total,q,d in [('ZL',4023,[2606,2757,2866,2883],[309,319,321],[207,198,194]),('IT',4066,[2635,2775,2900,2924],[311,315,318],[207,205,198])]:
    rows={(r['sample'],r['history'],r['donor']):r for r in read('local.tsv') if r['reading']==ed}
    get=lambda a,b,c:int(rows[a,b,c]['correct'])
    assert int(rows['all','plain','line']['n'])==n
    assert [get('all',h,t) for h in ('plain','page') for t in ('line','partner')]==total
    for sample,expected in [('matched_qok',q),('matched_d',d)]:
        assert int(rows[sample,'page','line']['pages'])==40
        assert [get(sample,'page',t) for t in ('line','pool','partner')]==expected
    for h in ('plain','page'):
        for t in ('line','pool','partner','partner_without_d_qok'):
            assert get('all',h,t)==get('M+T',h,t)+get('other',h,t)==get('first_line',h,t)+get('later',h,t)
print('Verified cross-transcription overlap, paired-leaf counts, group totals and comparisons.')
