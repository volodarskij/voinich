"""Cross-check counts, exclusions, equivalence of grouped records, and links."""
import csv, re
from collections import Counter
from pathlib import Path
import numpy as np
from merge import HERE, info, single_labels
from transfer import paired
from control import matched

def rows(path):
    with (HERE/(path+'.tsv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f, delimiter='\t'))

def test():
    loc=rows('locations')
    words=rows('words')
    assert len(set(r['word'] for r in loc))==len(words)==7083
    assert Counter(r['kind'][0] for r in loc)=={'P':34140,'L':1091}
    assert sum(map(lambda r:int(r['strict']),loc))==544
    assert len(set((r['line'],r['index']) for r in loc))==len(loc)
    counts=Counter(r['word'] for r in loc)
    assert all(counts[r['word']]==int(r['P'])+int(r['L']) for r in words)
    strict=Counter((r['kind'],r['word']) for r in loc if r['strict']=='1')
    assert strict==Counter((t,w) for p,k,t,w in single_labels(1,''))
    assert sum(c for (t,w),c in strict.items() if t in ('Lf','Lc') and 'od' in w)==15
    assert sum(c for (t,w),c in strict.items() if t in ('Ln','Lt') and 'od' in w)==0
    assert len([r for r in rows('families') if r['mode']=='ZL' and r['test']=='all'])==142
    p=Counter(r['section'] for r in loc if r['kind'].startswith('P') and info(r['page'])['hand']=='2' and 'od' in r['word'])
    assert p['B']==22 and p['H']==133
    assert all(r['held']!=r['label_sheet'] or r['kind'] in ('Ln','Lt') for r in rows('projections'))
    for table in ('projections','seeds','decisions','by_sheet','families','frames','controls'):
        assert all(None not in r and None not in r.values() for r in rows(table))
    assert len(rows('nested'))==75
    assert len(rows('decisions'))==585
    for r in rows('decisions'):
        assert info(r['page'])['bifolio'] in (r['held_B'],r['held_H'])
    assert [int(r['voted_correct']) for r in rows('performance') if r['section']=='all']==[31,27,27]
    # Non-random, strongly marked toy data and flat controls.
    case={'B':['do','do','do'],'H':['od','od','od']}
    assert matched(case,'~od','counts')[5:7]==(0.,1.)
    toy={'f84r':1,'f84v':0,'f75r':1,'f75v':0}
    assert paired(toy,toy,list(toy),N=20)[0][-1][0]==1
    assert np.all(paired(dict.fromkeys(toy,1),toy,list(toy),N=20)[0][-1]==.5)
    for link in re.findall(r'\]\(([^)]+)\)',(HERE/'README.md').read_text(encoding='utf8')):
        assert (HERE/link).exists(),link
    print('Checks passed')

if __name__=='__main__':test()
