"""Recheck every surviving candidate against contiguous spans beyond its fit."""
from grid import *
from itertools import groupby
def leaf(name):
    return re.match('f[0-9]+|fRos',name)[0]
def segments(mode):
    for p,l,k,ws,gaps in paragraphs(mode):
        for i,w in enumerate(ws):
            if not w:continue
            for j in range(i+1,min(i+8,len(ws))):
                if not ws[j] or gaps[j]!='.':break
                yield l,i+1,tuple(ws[i:j+1])
def process():
    idx=defaultdict(list)
    for r in read('readings/candidates.tsv')+read('readings/weak_candidates.tsv'):
        if r['status']!='failed':idx[r['key_id']].append(r)
    tr=defaultdict(dict)
    for v in ['ZL','IT','ZL+']:
        z=defaultdict(list)
        for l,i,t in segments(v):z[t].append((l,i))
        tr[v]=z
    consensus={}
    for t,loc in tr['ZL'].items():
        same=set.intersection(*[set(l for l,i in tr[v].get(t,[])) for v in tr])
        if same:consensus[t]=sorted(same)
    print('survivors',len(idx),'shared',len(consensus),flush=True)
    tested=defaultdict(list)
    for k,rr in idx.items():
        r=rr[0]
        used={leaf(l) for item in rr for l in item['loci'].split(',')}
        d=int(r['direction']);key={w['eva']:w['reading'] for w in rr}
        tested[r['unit'],r['collection'],frozenset(key.items()),d,tuple(sorted(used))].append(k)
    corpora=books()
    order=sorted(tested,key=lambda k:(k[:2],sorted(k[2]),k[3:]))
    out=[];details=[];grp=defaultdict(Counter)
    cache={}
    for (unit,cat),cases in groupby(order,lambda z:z[:2]):
        seq=corpora[cat]
        text='!'.join((''.join(ws) if unit=='letter' else '|'+ '|'.join(ws)+'|') for n,ws in seq)
        @lru_cache(None)
        def present(vals):
            x=''.join(vals) if unit=='letter' else '|'+ '|'.join(vals)+'|'
            return x in text
        for test in cases:
            _,_,vals,d,skip=test
            key=dict(vals)
            selected=tested[test]
            if frozenset(key) not in cache:
                cache[frozenset(key)]=[t for t in consensus if all(w in key for w in t)]
            records=[]
            for t in cache[frozenset(key)]:
                other=[l for l in consensus[t] if leaf(l) not in skip]
                if not other:continue
                dec=tuple(key[w] for w in t[::d]); good=present(dec)
                records.append((len(t),len(set(map(leaf,other))),good,' '.join(t),('' if unit=='letter' else ' ').join(dec),' '.join(other)))
            records.sort(key=lambda t:(t[0],-t[1],t[3]))
            if 'K000296' in selected:
                details=[dict(k=a,leaves=b,found=int(c),eva=x,value=y,loci=z) for a,b,c,x,y,z in records]
            for k in selected:
                r=idx[k][0]
                simple={x:r[x] for x in ('key_id','version','status','unit','collection')}
                for min_pages in [2,1]:
                    seen=[rec for rec in records if rec[1]>=min_pages];bad=[rec for rec in seen if not rec[2]]
                    out.append(dict(**simple,min_leaves=min_pages,spans=len(seen),fails=len(bad),
                             first=bad[0][3] if bad else '',reading=bad[0][4] if bad else '',loc=bad[0][5] if bad else ''))
                    ct=grp[r['version'],unit,r['status'],min_pages]
                    ct['total']+=1;ct['testable']+=bool(seen);ct['bad']+=bool(bad)
    save('bridge.tsv',out);save('latin_key.tsv',details)
    save('bridge_totals.tsv',[dict(version=v,unit=u,status=s,min_leaves=j,total=c['total'],testable=c['testable'],bad=c['bad'],compatible=c['testable']-c['bad']) for (v,u,s,j),c in sorted(grp.items())])
if __name__=='__main__':
    from functools import lru_cache
    process()
