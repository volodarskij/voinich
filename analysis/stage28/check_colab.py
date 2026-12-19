"""Check the Colab readback against the uploaded code, without executing any of it."""
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
OUT = HERE/'colab'


def main():
    original = json.loads((HERE/'Voynich_28_Transformer.ipynb').read_text())
    saved = json.loads((OUT/'3d9076543573.ipynb').read_text())
    source = lambda doc: [''.join(c['source']).strip() for c in doc['cells']]
    assert source(original) == source(saved)
    cells = [c for c in saved['cells'] if c['cell_type']=='code']
    assert [c['execution_count'] for c in cells] == list(range(1,9))
    outputs = [o for c in cells for o in c['outputs']]
    assert not any(o['output_type']=='error' for o in outputs)
    text = '\n'.join(''.join(o['text']) for o in outputs if 'text' in o)
    assert 'GPU · Tesla T4' in text
    records = re.findall(r'(\d+)/32\s+([a-z]+)-([A-Z]+)-(\d+)-10\s+([.\d]+)%\s+([.\d]+)%\s+([.\d]+) c', text)
    assert [int(r[0]) for r in records] == list(range(1,33))
    assert {(r[1],r[2],r[3]) for r in records} == {
        (s,f,k) for s in ('zl','it','latin','shuffle') for f in ('T','MA','GFDON','CEBHSQ') for k in ('28','73')}
    summary = json.loads(re.search('VOYNICH28 full cuda (.*)', text)[1])
    with (HERE/'baseline.csv').open() as fp:
        ref = {(r['corpus'],r['task']):r for r in csv.DictReader(fp) if r['held']=='all'}
    assert Counter((r['corpus'],r['task']) for r in summary)==Counter(ref.keys())
    for r in summary:
        base = ref[r['corpus'],r['task']]
        n = r['n']
        assert n==int(base['pairs']) and r['baseline']==float(base['accuracy_pct'])
        assert r['accuracy']==round(100*r['correct']/n,2)
        assert abs(r['delta_pp']-100*(r['correct']-int(base['correct'])-.5*int(base['ties']))/n) < .0051
    (OUT/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    with (OUT/'runs.csv').open('w', newline='') as fp:
        w=csv.writer(fp)
        w.writerow(('run','source','held','seed','accuracy_pct','baseline_pct','seconds'))
        w.writerows(records)
    with (HERE/'baseline.csv').open() as fp:
        sizes = {(r['corpus'],r['held']):int(r['pairs']) for r in csv.DictReader(fp)
                 if r['task']=='main'}
    totals = defaultdict(float)
    for _,s,f,k,pct,_,_ in records:
        totals[s,k] += sizes[s,f]*float(pct)
    # Colab prints individual run accuracies to 0.1 percentage point only.
    with (OUT/'seeds.csv').open('w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(('corpus','seed','estimated_pct','rounding_bound_pp'))
        for (s,k),total in sorted(totals.items()):
            w.writerow((s,k,round(total/sizes[s,'all'],3),0.051))
    print('GPU',len(records),'runs',round(sum(float(r[-1]) for r in records),2),'seconds total')


if __name__ == '__main__':
    main()
