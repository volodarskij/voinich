"""Sensitivity to the count correction. Never use corrections for fitting."""
from collections import defaultdict
import csv,math
import numpy as np
from stars import BASE,marks,table,groups,matching,simulate,N

def corrections():
    readings={r[0]:r for r in marks()}
    changed={}
    for item in csv.DictReader((BASE/'stars_review.tsv').open(),delimiter='\t'):
        a=item['address']
        r=readings[a]
        assert r[3]==int(item['card']) and r[4]==item['scan'] and r[9]==int(item['original'])
        count=int(item['review'])
        pts=[tuple(map(int,z.split(','))) for z in item['points_clockwise'].split()]
        assert len(pts)==count
        assert all(20<math.hypot(x-r[5],y-r[6])<92 for x,y in pts)
        angles=[math.atan2(y-r[6],x-r[5]) for x,y in pts]
        arc=[math.degrees((b-a)%(2*math.pi)) for a,b in zip(angles,angles[1:]+angles[:1])]
        assert abs(sum(arc)-360)<.01 and min(arc)>12 and max(arc)<102,(a,arc)
        if count!=r[9]:changed[a]=count
    assert changed=={'f72r1.8':8}
    return changed


def main():
    changed=corrections()
    items=marks()
    loc={r[0]:(r[1],r[2]-1) for r in items}
    out=[]
    for rule in ['corrected','omit_disputed']:
        for j in [9,10]:
            data=defaultdict(list)
            for r in items:
                k=r[j] if r[0] not in changed else changed[r[0]] if rule=='corrected' else 0
                data[r[1]].append(k)
            data={k:np.array(v) for k,v in data.items()}
            for include in [0,1]:
                pair=matching(groups('strict'),loc,include,0)
                stats=simulate(data,pair,'rotation',721617,N)
                out.append([rule,j==10,include,*stats])
                print(*out[-1])
    table('stars_sensitivity.tsv','rule with_uncertain include_okeey pairs comparable same expected excess sd ge n tail',out)

if __name__=='__main__':main()
