from bits import *
from source import load
from itertools import groupby
for b in FILES:
    events=load(D/f'{b}-bits.tsv')
    streams=load(D/f'{b}-streams.tsv')
    for f in ('all','K','C','G'):
        x=[r for r in events if f=='all' or r['family']==f]
        assert ''.join(r[f] for r in streams)==''.join(r['bit'] for r in x)
        stats={r['test']:float(r['actual']) for r in load(D/f'{b}-bit-tests.tsv') if r['stream']==f}
        for k in (4,8,12,16):
            c=Counter(r[f][i:i+k] for r in streams for i in range(len(r[f])-k+1))
            assert sum(v*(v-1)//2 for v in c.values())==stats['repeat_'+str(k)]
        if f=='all':
            print(b,len(streams),c.most_common(3))
    for tag in ('','-strict'):
        if not (D/f'{b}{tag}-bit-tests.tsv').exists():continue
        rows=load(D/f'{b}{tag}-bit-tests.tsv')
        print(b,tag,'period',min(float(r['adjusted']) for r in rows if r['test'].startswith('period')))
        if tag:
            for r in rows:
                if r['stream']=='all' and r['test'].startswith(('equal_1','mixed_','repeat_16')):print(r['test'],r['actual'],round(float(r['mean']),3),r['adjusted'])
