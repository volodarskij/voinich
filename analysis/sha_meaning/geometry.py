"""Recheck ring assignments by polar order, without overwriting original values."""
import math,csv
from collections import defaultdict
import numpy as np
from stars import BASE, table, groups, matching, simulate, ISSUES, N
from loci import folio
from rings import rings,ray_relation
from review import corrections
# These alternatives account for opposite clock directions on the digitized
# two-panel scan. No recovered, previously uncounted observations are added.
REALIGN={'f72v3.9':'f72v3.17','f72v3.17':'f72v3.9',
         'f72v2.19':'f72v2.9','f72v2.9':None,
         'f72v3.2':None,'f72v3.19':None}
CUT=set(REALIGN)|{'f72v2.8'}


def polar(a,x,y):
    if not x:return None,0
    b=next(s[3] for s in folio(a.split('.')[0])['lines'] if s[1]=='C')
    u=x-(b[0]+b[2])/2;v=(b[1]+b[3])/2-y
    return math.degrees(math.atan2(u,v))%360,math.hypot(u,v)


def inspect():
    data=list(csv.DictReader((BASE/'ray_final.tsv').open(),delimiter='\t'))
    boxes={r['address']:r for r in csv.DictReader((BASE/'stars_cards.tsv').open(),delimiter='\t')}
    profiles=defaultdict(list)
    byaddr={r['address']:r for r in data}
    reports=[]
    for r in data:
        a=r['address'];ring=r['ring']
        b=boxes[a]
        t,r0=polar(a,float(b['x']),float(b['y']))
        if t is not None:profiles[ring,'label'].append(t)
        row=[ring,a,int(r['position']),b['x'],b['y'],round(t,1) if t is not None else '']
        for who,k in [('first',a),('ordered',REALIGN.get(a,a))]:
            if k and int(byaddr[k]['assigned']):
                px=byaddr[k];v,rad=polar(a,int(px['x']),int(px['y']))
                profiles[ring,who].append(v)
                row.extend([k,px['x'],px['y'],round(v,1),round(rad,1)])
            else:row.extend(['']*5)
        reports.append(row)
    summary=[]
    for (r,kind),az in profiles.items():
        gaps=(np.roll(az,-1)-az)%360
        summary.append([r,kind,len(az),round(gaps.sum()/360),round(min(gaps),1),round(max(gaps),1)])
        if kind=='ordered':assert round(gaps.sum()/360)==1
    table('stars_geometry.tsv','ring label pos box_x box_y box_angle initial x y angle radius ordered alt_x alt_y alt_angle alt_radius',reports)
    table('stars_turns.tsv','ring kind n turns gap_min gap_max',summary)


def adjusted(mode,rule):
    b=rings(mode)
    values={r[0]:r[2:] for obs in b.values() for r in obs}
    m={k:None for k in CUT} if rule=='omit_doubt' else REALIGN if rule=='ordered' else {}
    if rule=='omit_rings':
        return {k:v for k,v in b.items() if k not in ISSUES}
    for ring,obs in b.items():
        b[ring]=[(a,t,*values.get(m.get(a,a),(0,0,0))) for a,t,*_ in obs]
    return b


def main():
    inspect()
    detail=[];sensitivity=[]
    for mode in ('strict','ZL','IT'):
        for rule in ('original','ordered','omit_doubt','omit_rings'):
            b=adjusted(mode,rule)
            ids={r[0]:(k,i) for k,v in b.items() for i,r in enumerate(v)}
            pairs=matching(groups(mode),ids,0,0)
            for i,name in enumerate(('review','auto'),2):
                a={k:np.array([r[i] for r in obs]) for k,obs in b.items()}
                stats=simulate(a,pairs,'rotation',721617,N)
                sensitivity.append([mode,rule,name,*stats])
                if mode=='strict':print(rule,name,*stats,flush=True)
            out=ray_relation(mode,b)
            detail.extend([[rule,*r] for r in out])
    table('stars_location_sensitivity.tsv','mode rule sample pairs comparable equal expected excess sd ge n tail',sensitivity)
    table('ring_location_sensitivity.tsv','rule mode source scope feature comparable equal expected excess avg sd ge n tail',detail)


if __name__=='__main__':main()
