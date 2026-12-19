from core import read
from collections import defaultdict
def artwork():
    rows=read('tall/repeat_ovals.tsv')
    old={r['number']:r for r in read('tall/oval_results.tsv')}
    initial={r['number']:r for r in read('tall/oval_index.tsv')}
    positions=defaultdict(list)
    for r in rows:positions[r['number']].append(r)
    ov=[]
    for n,(a,b) in positions.items():
        def q(r):
            return [*[float(r[k]) for k in ('x','y','theta','size')],int(r['n_a']),r['linear'],r['near'],r['seeds'],int(r['stable'])]
        assert len(ov)+1==int(n)
        assert a['series']=='fixed' and b['series']=='centre'
        tag=initial[n]
        ov.append(dict(n=int(n),id=a['locus'],j=int(a['group']),code=a['EVA'],ix=int(a['offset'])-1,i=int(a['file']),z=a['ZL'],t=a['IT'],
             flag=a['sample'],left=tag['previous'],p=q(a),m=q(b),first=old[n]['n_a']))
    base=read('tall/choices.tsv')
    words=[[r['locus'],int(r['map_position']),r['EVA'],*[r[k] for k in ('shape','ordinary','davis','other','delete')]] for r in base]
    idx=defaultdict(lambda:[[],[]])
    for r in read('tall/occs.tsv'):
        if r['EVA']:idx[r['EVA']][int(r['edition']=='IT')].append([r['locus'],int(r['map_position']),int(r['position'])])
    assert len(ov)==150 and len(words)==1807
    return dict(ov=ov,words=words,idx=idx)
