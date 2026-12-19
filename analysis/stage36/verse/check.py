"""Cross-check published TSVs without fitting a new score."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from statistics import mean
import csv
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B.parent))
import iv

def get(file):
    with open(B/file, encoding='utf-8') as f:
        return list(csv.DictReader(f,delimiter='\t'))

def close(a,b):
    assert abs(float(a)-float(b))<1e-6,(a,b)

def group(vals,row):
    assert len(vals)==int(row['N'])
    close(mean(vals),row['mean'])

def check():
    tests={(r['data'],r['test']):r for r in get('tests.tsv')}
    controls={(r['book'],r['test']):r for r in get('controls.tsv')}
    cuts=get('cut_profile.tsv')
    quads=get('four_lines.tsv')
    for key in ('ZL','ZL_join','IT'):
        rr=[r for r in iv.read(key[:2],key.endswith('_join')) if r.q=='M' and r.kind.startswith('P')]
        expected=[(a.name,b.name) for a,b in zip(rr,rr[1:]) if a.p==b.p]
        data=get('transitions'+('' if key=='ZL' else '_'+key)+'.tsv')
        assert expected==[(d['left'],d['right']) for d in data]
        assert len(expected)==772
        byid={r.name:r for r in rr}
        interior={}
        bridges=[]
        for d in data:
            l,r=d['left'],d['right']
            a,b=byid[l],byid[r]
            assert d['left_last']==a.words[-1] and d['right_first']==b.words[0]
            assert bool(d['score'])==bool(a.words[-1] and b.words[0])
            assert bool(d['delta'])==bool(d['score'] and d['reverse'])
            if d['delta']:
                close(d['delta'],float(d['score'])-float(d['reverse']))
                if d['interior']=='1':
                    assert not (a.start or a.end or b.start or b.end)
                    interior[l,r]=float(d['delta'])
            if d['pair_delta']:
                assert d['odd']=='0' and d['interior']=='1'
                close(d['pair_delta'],float(d['score'])-float(d['pair_alt']))
                bridges.append(float(d['pair_delta']))
        group(interior.values(),tests[key,'line'])
        group(bridges,tests[key,'couplet'])
        profile=[x for x in cuts if x['book']==key]
        assert len(profile)==len(interior)
        for x in profile:
            close(x['actual'],interior[x['left'],x['right']])
        for before,after,test in [('minus1','plus1','adjacent'),('mid_l','mid_r','middle')]:
            diffs=[(float(x[before])+float(x[after]))/2-float(x['actual']) for x in profile if x[before] and x[after]]
            group(diffs,controls[key,test+'_less_actual'])
        for q in quads:
            if q['book']==key:
                close(q['delta'],float(q['sBC'])-float(q['sDA']))
                close(q['delta'],float(q['direction'])+float(q['proximity']))
        print(key, len(data), 'transitions,',len(interior),'interior,',len(bridges),'bridges, passed')
    assert get('transitions_IT.tsv')==get('transitions_IT_join.tsv')

if __name__=='__main__':
    check()
