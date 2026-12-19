"""Exploratory location of the only m, with fully readable adjacent lines."""
from confirm import *
def isolated(rows,strict):
    items=[]
    for a,r in zip(rows,rows[1:]):
        if not crosses(a,r) or r.end or not all(a.words+r.words):continue
        if 'm' in ''.join(a.words) or ''.join(r.words).count('m')!=1:continue
        f,s=parse(r.words[-1])
        if f is None:continue
        candidates=[]
        for i,w in enumerate(r.words):
            if not i or parse(w)[0]!=f:continue
            if strict and not all(j=='.' for j in r.cuts[i-1:]):continue
            candidates.append(w)
        if len(candidates)<2 or not any(w.endswith('m') for w in candidates):continue
        items.append(dict(name=r.name,bifolio=fol(r.p)['bifolio'],prefix=f,
                         n=len(candidates),last=int(s==0),previous=a.raw,current=r.raw))
    null=np.ones(1)
    for it in items:
        p=1/it['n'];null=np.convolve(null,[1-p,p])
    hits=sum(it['last'] for it in items)
    return dict(n=len(items),hits=hits,expected=np.arange(len(null))@null,p=null[hits:].sum()),items

if __name__=='__main__':
    out=[];examples=[]
    for book in ('ZL','IT'):
        rows=data(False,book)
        for strict in (False,True):
            x,items=isolated(rows,strict)
            out.append(dict(book=book,strict=strict,**x))
            examples.extend(dict(book=book,strict=strict,**a) for a in items)
    write('isolated.tsv',out)
    write('isolated-examples.tsv',examples)
