"""Independent invariance checks, synthetic controls, and accounting for all samples."""
from reader import difference,tokenize
from new_order import D,tables
from iv import read,B
from paths import save,rng
from collections import Counter,defaultdict
import csv,hashlib,json
import numpy as np
def table(f):
    return list(csv.DictReader((B/f).open(),delimiter='\t'))
def pol(x):return 0 if abs(x)<1.e-7 else (1 if x>0 else -1)
def main():
    W=tables()
    trained=W['-']
    assert tokenize('<%>a.o.k[a:e]dy.t<$>')==['a','o','-','t']
    assert tokenize('saiin,ol.qokedy')==['saiin','ol','qokedy']
    assert [r.name for r in read() if 'okeodaly' in r.words]==['f71v.1','f72r1.1']
    cyc=table('paths/cycles.tsv')
    for ed in ['ZL','IT']:
        lookup={r.name:r for r in read(ed)}
        if ed=='ZL':
            for line in table('direction/test.tsv'):
                r=lookup[line['loc']]
                w=[u or '-' for u in r.words]
                m=W.get(r.q,trained)
                d=difference(w,m)
                assert (pol(d)+1)/2==float(line['score'])
                assert abs(d+difference(w[::-1],m))<1e-7
            rand=rng('cycles')
            control=[]
            for row in cyc:
                if row['edition']!=ed or row['kind']!='Cc':continue
                r=lookup[row['loc']]
                w=[u or '-' for u in r.words]
                m=W.get(r.q,trained)
                d=difference(w,m,True)
                assert abs(d-float(row['forward_adv']))<1.e-6
                assert abs(d-difference(w[3:]+w[:3],m,True))<1.e-7
                assert abs(d+difference(w[::-1],m,True))<1.e-7
                b=[(pol(difference(rand.permutation(w).tolist(),m,True))+1)/2 for _ in range(499)]
                control.append(b)
            z=np.array(control).sum(axis=0)
            print('Rings shuffled 499',len(control),'mean and 95%',round(z.mean(),3),np.quantile(z,[.025,.975]))
    sim=[]
    key=json.loads((B/'blind/truth/keys.json').read_text())['keys']
    for f,k in key.items():
        lines=(B/'blind/public'/f).read_text().splitlines()
        u=np.array([difference(l.split(),trained) for l in lines])
        sim.append(dict(id=f[:2],op=k['op'],message=int(bool(k['message'])),score=float(np.mean([.5+pol(v)/2 for v in u]))))
    save('artificial_direction.tsv',sim)
    for j in [0,1]:
        scores=[r['score'] for r in sim if r['message']==j]
        print('direction synthetic',j,np.mean(scores),min(scores),max(scores))
    values={}
    for r in sim:
        values.setdefault(r['op'],[]).append(r['score'])
    assert len(table('blind/audit.tsv'))==24
    for f in ['transfer/photos','images']:
        lines=defaultdict(list)
        for r in table(f+'/lines.tsv'):lines[r['scan']].append(int(r['y']))
        for r in table(f+'/manual.tsv'):
            y=int(r['y'])
            assert int(r['nearest'])==min(range(len(lines[r['scan']])),key=lambda j:abs(y-lines[r['scan']][j]))+1
    assert len(table('transfer/trial/answer.tsv'))==194
    assert len(table('paths/calendar.tsv'))==66
    assert sum(1 for x in table('paths/rare.tsv') if x['outer']=='1' and x['both'])==1
    for k in ('gap','q_stem'):
        x=[r for r in table('paths/summary.tsv') if r['test']=='ZL_'+k][0]
        assert float(x['p'])<.05/3 and float(x['min_removed_score_only'])>0
    deletion=table('paths/deletion.tsv')
    assert min(float(x['gap']) for x in deletion)>0
    assert all(float(x['q_stem'])<0 for x in deletion if x['omit']=='T')
    assert all(float(x['q_stem'])>0 for x in deletion if x['omit']!='T')
    print('PASS')
if __name__=='__main__':main()
