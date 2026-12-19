"""Pack the ZL catalogue into one offline, filterable page."""
from roles import *
import json,re
def pack():
    info={r['word']:r for r in read('visual/words.tsv')}
    stats={r['word']:r for r in read('identity.tsv') if r['mode']=='ZL' and r['split']=='bifolio'}
    grid={r['eva']:[r['row'],r['tail']] for r in read('forms.tsv')}
    sample=defaultdict(list)
    for r in read('latin_example.tsv'):
        if r['rule']=='four':sample[r['eva']].append(r['word'])
    keys=defaultdict(dict)
    for r in read('readings/candidates.tsv'):
        if r['key_id'] in ('K041760','K000296','K028316','K028420'):keys[r['eva']][r['key_id']]=r['reading']
    def parse(s):
        return {k:int(v) for k,v in (p.split('=') for p in s.split(',') if p)}
    lines={l:' '.join(w or '?' for w in ws) for p,l,t,ws,gaps in paragraphs('ZL')}
    uses=defaultdict(list);profile=defaultdict(Counter)
    for q,b,p,l,i,w,u,v,r,s in tokens():
        c=profile[w]
        c['first']+=r in ('first','solo')
        c['last']+=r in ('last','solo')
        c['left']+=bool(u);c['after']+=u.endswith('y')
        c['right']+=bool(v);c['before']+=v.startswith('q')
        c['both']+=int(u.endswith('y') and v.startswith('q'))
        uses[w].append([l,i])
    lab=defaultdict(list)
    for r in read('visual/locations.tsv'):
        if r['kind'].startswith('L'):lab[r['word']].append([r['line'],r['kind'],int(r['strict'])])
    out=[]
    for w,r in info.items():
        n=int(r['P']);m=int(r['L']); assert (n,m)==(len(uses[w]),len(lab[w]))
        d=stats.get(w,{})
        out.append(dict(w=w,n=n,m=m,g=grid.get(w),s=parse(r['P_sections']),f=parse(r['strict_labels']),
          t=lab[w],p=uses[w],c=profile[w],b=sample[w],k=keys[w],
          hit=float(d['LRPS_hit']) if d else None,similar=d.get('closest_others','')))
    return sorted(out,key=lambda r:(-r['n'],-r['m'],r['w'])),lines
if __name__=='__main__':
    data=pack()
    txt=(HERE/'atlas.template').read_text()
    (HERE/'atlas.html').write_text(txt.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')))
