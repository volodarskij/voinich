"""Beyond contiguous neighbours, test even gappy predictions on untouched folios."""
from bridge import *
from scan import read as lines
from functools import lru_cache
import random

def alignment(text,maxlen):
    arr=np.frombuffer(text.encode(),dtype='u1')
    valid=arr!=35
    ends=np.cumsum(np.r_[0,~valid],dtype='i4')
    @lru_cache(None)
    def hits(w):
        # Exclude book boundaries and non-letters '#'. Every unassigned word is free.
        n=len(w)
        fixed=[(j,ord(c))for j,c in enumerate(w) if c!='_']
        s,j=fixed[0]
        starts=np.where(arr[s:s+len(arr)-n+1]==j)[0]
        for offset,val in fixed[1:]:
            starts=starts[arr[starts+offset]==val]
        starts=starts[ends[starts+n]==ends[starts]]
        return len(starts),text[starts[0]:starts[0]+n] if len(starts) else ''
    return hits

def main():
    hit=[r['key_id'] for r in read('bridge.tsv') if r['min_leaves']=='1' and r['fails']=='0' and int(r['spans'])]
    keys=defaultdict(dict);skip=defaultdict(set)
    for r in read('readings/candidates.tsv'):
        if r['key_id'] in hit:
            assert r['unit']=='letter' and r['collection']=='Latin' and r['direction']=='1'
            key=r['key_id']
            keys[key][r['eva']]=r['reading']
            skip[key].update(leaf(l) for l in r['loci'].split(','))
    for r in read('readings/predictions.tsv'):
        if r['key_id'] in hit:skip[r['key_id']].add(leaf(list(r.values())[1]))
    assert all(len(s)==6 for s in skip.values())
    text='#'.join(''.join(ws)for _,ws in books()['Latin'])
    hits=alignment(text,40)
    rng=random.Random(9386)
    for i in range(100):
        a=rng.randrange(len(text)-16)
        word=text[a:a+16]
        if '#' in word:continue
        masked=''.join(c if i%2 else '_' for i,c in enumerate(word))
        assert hits(masked)[0]>0
    corp={mode:lines(mode) for mode in ('ZL','IT','ZL+')}
    results=[];st=[]
    for k,key in sorted(keys.items()):
        for layer in ('all','agreed','dots'):
            pool=[]
            for p,l,t,ws,gaps in paragraphs('ZL+'):
                if leaf(l) in skip[k] or '' in ws:continue
                if layer!='all' and any(d.get(l)!=[t,ws] for d in corp.values()):continue
                if layer=='dots' and any(g!='.' for g in gaps[1:-1]):continue
                mask=''.join(key.get(w,'_')for w in ws)
                known=len(mask)-mask.count('_')
                if known<4:continue
                cnt,sample=hits(mask)
                pool.append(dict(key=k,scope=layer,locus=l,eva=' '.join(ws),mask=mask,fixed=known,matches=cnt,example=sample))
            pool.sort(key=lambda r:(-r['fixed'],r['locus']))
            failed=[r for r in pool if not r['matches']]
            results.extend(pool)
            st.append(dict(key=k,scope=layer,lines=len(pool),missing=len(failed),leaves_missing=len({leaf(r['locus'])for r in failed}),worst=pool[0]['locus'] if pool else ''))
    save('gaps.tsv',results);save('gap_counts.tsv',st)
if __name__=='__main__':main()
