"""Account for rank cutoffs, shared hits and paired recovery counts."""
from pick import *
from collections import defaultdict
def cover():
    floors={r['mode']:float(r['limit']) for r in rows('limits')}
    matches=rows('matches')
    slots={(r['mode'],r['mirror'],r['page'],r['local']):r['id'] for r in rows('ranks')+rows('extra_ranks') if r['pilot']=='0'}
    other=defaultdict(list)
    past=read('find/pairs.tsv')
    for r in past:
        if r['mode']=='ctx' and r['tag'][0]=='p':
            other[r['page'],r['mirror'],r['tag'][-1]].append((tuple(float(r[k]) for k in ('x','y','u','v')),r['score']))
    here=defaultdict(list)
    for r in matches:
        here[r['page'],r['mirror'],'D' if int(r['down']) else 'R',r['mode']].append((field(r),r))
    toprow=[];hits=[]
    for r in rows('limits'):
        tag=r['mode'];mir=r['mirror']
        kept=sorted([m for m in matches if m['mode']==tag and m['mirror']==mir],key=key)
        subset=[]
        for i,m in enumerate(kept,1):
            if float(m['score'])<floors[tag]:break
            site=m['page'],mir,'D' if int(m['down']) else 'R'
            location=field(m)
            shared=[max([float(v['score']) for q,v in here[(*site,s)] if separate(q,location)<18],default=0) for s in floors]
            old=max([float(v) for q,v in other[site] if separate(q,location)<18],default=0)
            card=slots[tag,mir,m['page'],m['rank']]
            subset.append([tag,mir,i,card,m['score'],m['page'],site[2],*location,*shared,old])
        assert len(subset)==int(r['ge'])
        hits+=subset
        toprow.append([tag,mir,len(subset),sum(p[6]=='D' for p in subset),sum(p[6]=='R' for p in subset),
                       *[sum(p[i]>=t for p in subset) for i,t in enumerate(floors.values(),11)],
                       sum(p[-1]>0 for p in subset),sum(p[-1]>=.891344 for p in subset)])
    table('overlap','mode mirror n D R narrow large base in_old_list old_pass',toprow)
    table('inspected','mode mirror global_rank card score page kind cx cy yx yy narrow large base prior',hits)
    all_scores=rows('recovered')
    out=[]
    for s,t in floors.items():
        for level in ['all','light','dense']:
            v=[q for q in all_scores if q['source']=='previous' and q['method']==s and level in (q['background'],'all')]
            pairs=[(float(q['previous'])>=.891344,float(q['score'])>=t) for q in v]
            out.append([s,level,len(v),len(set(r['page'] for r in v)),*[pairs.count((i,j)) for i,j in [(0,0),(0,1),(1,0),(1,1)]]])
    table('paired','mode level n pages neither new_only old_only both',out)
if __name__=='__main__':cover()

