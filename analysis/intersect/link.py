"""Look for exact conflicts among wholly agreed lines using simultaneous constraints."""
from gaps import *
from functools import lru_cache
from scan import read as lines
from itertools import combinations
def compile_bank(seq):
    text='#'.join(''.join(ws)for _,ws in seq)
    arr=np.frombuffer(text.encode(),dtype='u1')
    end=np.cumsum(np.r_[0,arr==35],dtype='i4')
    @lru_cache(None)
    def choices(mask,eq):
        n=len(mask)
        fixed=[(j,ord(c))for j,c in enumerate(mask) if c!='_']
        s,j=fixed[0]
        starts=np.where(arr[s:s+len(arr)-n+1]==j)[0]
        for offset,val in fixed[1:]:
            starts=starts[arr[starts+offset]==val]
        for a,b in eq:
            starts=starts[arr[starts+a]==arr[starts+b]]
        starts=starts[end[starts+n]==end[starts]]
        return tuple(sorted({text[a:a+n] for a in starts}))
    def candidates(ws,key):
        mask=''.join(key.get(w,'_')for w in ws)
        eq=tuple((ws.index(w),i) for i,w in enumerate(ws) if w not in key and ws.index(w)!=i)
        n=len(mask)-mask.count('_')+len(eq)
        if n<3 or mask.count('_')==len(mask):return mask,None
        return mask,choices(mask,eq)
    return candidates

def match(candidates,ws,key):
    mask,opts=candidates(tuple(ws),key)
    return mask,opts

def join_test(key,docs,candidates,want=40):
    info=[];index=defaultdict(list);bad=[];no=[]
    for l,ws in docs:
        mask,opts=match(candidates,ws,key)
        if opts is None:continue
        info.append(dict(locus=l,words=' '.join(ws),mask=mask,n=len(opts),first=' '.join(opts[:3])))
        if not opts:no.append(l);continue
        for w in set(ws)-key.keys():
            ix=ws.index(w)
            values=''.join(sorted({x[ix] for x in opts}))
            index[w].append((l,values,len(opts)))
    for w in sorted(index):
        for (u,a,na),(v,b,nb) in combinations(index[w],2):
            if leaf(u)==leaf(v):continue
            if set(a).isdisjoint(b):
                bad.append(dict(eva=w,locus1=u,letters1=a,n1=na,locus2=v,letters2=b,n2=nb))
    bad.sort(key=lambda t:t['n1']+t['n2'])
    return info,bad,no,index
def main():
    hit=[r['key_id'] for r in read('bridge.tsv') if r['min_leaves']=='1' and r['fails']=='0' and int(r['spans'])]
    keys=defaultdict(dict);skip=defaultdict(set)
    for r in read('readings/candidates.tsv'):
        if r['key_id'] in hit:
            key=r['key_id']
            keys[key][r['eva']]=r['reading']
            skip[key].update(leaf(l) for l in r['loci'].split(','))
    candidates=compile_bank(books()['Latin'])
    corp={mode:lines(mode) for mode in ('ZL','IT','ZL+')}
    docs=[]
    for p,l,t,ws,gaps in paragraphs('ZL'):
        if '' in ws or any(d.get(l)!=[t,ws] for d in corp.values()):continue
        if any(g!='.' for g in gaps[1:-1]):continue
        docs.append((l,ws))
    a=[];b=[];c=[]
    for k,key in sorted(keys.items()):
        matched,conflicts,absent,index=join_test(key,[(l,w)for l,w in docs if leaf(l) not in skip[k]],candidates)
        print(k,len(matched),len(conflicts),absent,conflicts[:2],flush=True)
        a.extend(dict(key=k,**r)for r in matched)
        b.extend(dict(key=k,**r)for r in conflicts)
        c.extend(dict(key=k,eva=w,locus=l,letters=ls,n=n) for w in sorted(index)for l,ls,n in index[w])
    save('link_spans.tsv',a);save('link_letters.tsv',c)
    if b:save('link_conflicts.tsv',b)
if __name__=='__main__':main()
