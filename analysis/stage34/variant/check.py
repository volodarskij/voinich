"""Integrity checks, including perturbing every word of two held-out quires."""
from suffix import *
from source import load
from math import isclose
def rows(name):
    return load(HERE/(name+'.tsv'))
def check():
    words=list(expand(tokens()))
    targets=[r for r in words if r.end and r.c in ['m','g']]
    assert Counter(r.c for r in targets)=={'m':575,'g':61}
    p=fit(words,targets,classes)
    for q in ['A','T']:
        changed=[r._replace(stem='qqq',c='r',end=0) if r.q==q else r for r in words]
        assert np.array_equal(p(q),fit(changed,targets,classes)(q))
    score=rows('scores')
    held=rows('held')
    for s in score:
        if s['group']!='ALL': continue
        tests=[r for r in held if r['dataset']==s['dataset'] and r['target']==s['target']]
        assert len(tests)==int(s['count'])
        for c in ordinary+['own','mix']:
            assert isclose(float(s[c]),np.mean([float(r[c]) for r in tests]))
    controls=[r for r in rows('suffix_scores') if r['dataset'].startswith('sim') and r['model']=='full' and r['group']=='ALL']
    assert len(controls)==6 and all(r['winner']==r['dataset'][4:] for r in controls)
    for tag in ('ZL','IT','ZLjoin'):
        for t,refs in [('m',['r','l','in','iin']),('g',['y'])]:
            tests=[r for fn in ('permutation','suffix_permutation') for r in rows(fn)
                   if r['dataset']==tag and r['strata']=='q+end' and r['target']==t and r['ref'] in refs]
            assert len(tests)==len(refs) and all(float(r['p'])==.0001 for r in tests)
    checks=rows('calibration')
    assert len(checks)==800 and sum(float(r['p16'])<.05 for r in checks)==1
    print('Counts, holdout invariance, means, suffix controls and permutation summaries verified.')
if __name__=='__main__':check()
