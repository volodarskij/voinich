"""Compare assignments of label sets and condition on both neighbors exactly."""
from collections import defaultdict, Counter
from itertools import permutations
from math import comb,factorial
from random import Random
import numpy as np
from bridge import collect,exact,constrained,report
from frame import mid,refs,normalized,blocks,META,table

def reassign(pages,labels,centers):
    n=len(pages)
    printout=[];ranks=[];scores=[]
    for q in (0,1):
        for scope in ('all','noM1','noM3','no_otedy'):
            chosen=[p for p in pages if scope!='no'+META[p]['bifolio']]
            size=len(chosen)
            def union(ws):
                return set(normalized(w,q) for w in ws if scope!='no_otedy' or normalized(w,1)!='otedy')
            a=[union(w for k,w in labels[p]) for p in chosen]
            b=[union(centers[p]) for p in chosen]
            z=np.array([[len(x&y) for y in b] for x in a],int)
            for i,p in enumerate(chosen):
                for j,u in enumerate(chosen):
                    printout.append([scope,q,p,u,len(a[i]),len(b[j]),z[i,j],','.join(sorted(a[i]&b[j]))])
            byb=defaultdict(list)
            for j,p in enumerate(chosen):byb[META[p]['bifolio']].append(j)
            def adjacent(v):
                s=sorted(range(size),key=lambda j:(len(v[j]),chosen[j]))
                return [s[i:i+2] for i in range(0,size,2)]
            for mode,mat in [('roots',z),('pages',(z>0).astype(int))]:
                obs=int(np.trace(mat))
                for kind,layout in [('free',None),('bifolio',list(byb.values())),('n_labels',adjacent(a)),('n_center',adjacent(b))]:
                    distribution=exact(mat) if layout is None else constrained(mat,layout)
                    scores.append([scope,q,size,mode,kind,*report(obs,distribution)])
            for label,mt in [('from_label',z),('from_text',z.T)]:
                for i,p in enumerate(chosen):
                    cells=mt[i];ties=int(np.sum(cells==cells.max()))
                    rank=1+int(np.sum(cells>cells[i]))
                    ranks.append([scope,q,label,p,size,mt[i,i],max(cells),rank,ties,
                       (1/ties if rank==1 else 0),int(rank==1 and ties==1)])
    return printout,ranks,scores


def rook_counts(left,right):
    # A row marked None cannot match. Same-token blocks are disjoint.
    n=len(left)
    assert n==len(right) and None not in right
    l=Counter(left);r=Counter(right)
    rook=[1]
    for w in sorted(set(l)&set(r)):
        ways=[comb(l[w],j)*comb(r[w],j)*factorial(j) for j in range(1+min(l[w],r[w]))]
        total=[0]*(len(rook)+len(ways)-1)
        for i,k in enumerate(rook):
            for j,m in enumerate(ways):total[i+j]+=k*m
        rook=total
    counts=[sum((-1)**(j-i)*comb(j,i)*rook[j]*factorial(n-j) for j in range(i,len(rook)))
            for i in range(len(rook))]
    assert min(counts)>=0 and sum(counts)==factorial(n)
    return counts


def check():
    rng=Random(18235)
    for n in range(1,8):
        for _ in range(20):
            l=rng.choices([None,'a','b','c'],k=n);r=rng.choices(['a','b','c'],k=n)
            brute=Counter(sum(a==b for a,b in zip(l,seq)) for seq in permutations(r))
            assert Counter({i:k for i,k in enumerate(rook_counts(l,r)) if k})==brute


def controls(xs):
    calibration=[];examples=[]
    for level in ('pg','quire'):
        groups=blocks(xs,lambda t:(getattr(t,level),t.word))
        select=[('all',0),('any',0),('self',0),('self',1),('out',0)]
        for label,q in select:
            marked={t for t in xs if label=='all' or refs(t,'all',q,label)}
            for exc in ('all','no99r','noM','no_otedy'):
                dist=np.array([1.])
                matches=eligible=fixed=n=0
                for group in groups:
                    if exc=='no_otedy' and normalized(group[0].word,True)=='otedy':continue
                    active=[t in marked and (exc!='no99r' or t.pg!='f99r') and
                            (exc!='noM' or t.quire!='M') for t in group]
                    if not any(active):continue
                    n+=sum(active)
                    left=[t.left if s else None for t,s in zip(group,active)]
                    right=[t.right for t in group]
                    observed=sum(a==b for a,b in zip(left,right))
                    if not set(left).intersection(right):continue
                    matches+=observed
                    counts=rook_counts(left,right)
                    mass=sum(counts)
                    if sum(x>0 for x in counts)>1:eligible+=sum(active)
                    else:fixed+=observed
                    law=np.array([k/mass for k in counts])
                    dist=np.convolve(dist,law)
                    if exc=='all' and label=='self' and q:
                        for k,t in enumerate(group):
                            if left[k]==right[k]:
                                examples.append([level,t.pg,t.tag,t.left,t.word,','.join(refs(t,'all',1,'self')),
                                        len(group),right.count(t.left),right.count(t.left)/len(group),
                                        observed,sum(law[observed:])])
                assert np.isclose(dist.sum(),1)
                calibration.append([level,label,q,exc,n,eligible,matches,round(np.arange(len(dist))@dist,5),
                              fixed,f'{dist[matches:].sum():.7g}'])
    table('frame_fixed.tsv','level labels strip_q exclusion eligible varying observed expected fixed p_high',calibration)
    table('frame_witness.tsv','level page tag bracket word labels opportunities favorable p_one same_word_count p_word',examples)


def main():
    check()
    pages,labels,texts=collect('ZL','bath','')
    assert len(pages)==10
    src=list(mid('both'))
    centers=defaultdict(list)
    for t in src:
        if t.left==t.right:centers[t.pg].append(t.word)
    a,b,c=reassign(pages,labels,centers)
    table('frame_matrix.tsv','scope strip_q label_page text_page n_label n_text n_both roots',a)
    table('frame_picks.tsv','scope strip_q direction page count correct best rank ties vote unique',b)
    table('frame_chance.tsv','scope strip_q n unit restrict actual expected ge permutations p_high',c)
    controls(src)


if __name__=='__main__':main()
