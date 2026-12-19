"""Separate identical labels on a page from words that coincide spatially."""
import csv,math
from collections import defaultdict, Counter
from itertools import product
import numpy as np
from loci import BASE, MODES, corpus, raw, folio, single_labels, info, table
from rings import close

PHOTOS={'bath':('Ln','Lt'),'plant':('Lf','Lc')}
LOC=['column','scale','nearest','five','horizontal']
N=19999


def assignable(p,scope,edition):
    f=folio(p);log=Counter()
    labels=[];sents=[]
    regions={};g=0;prev=False
    cap={a:w for pp,a,k,w in single_labels(4,'') if pp==p and k in PHOTOS[scope]}
    for line in f['lines']:
        key=line[0]
        if key not in corpus('ZL'):continue
        kind,ws=corpus('ZL')[key]
        islab=kind in PHOTOS[scope]
        if islab and not prev:g+=1
        regions[key]=g;prev=islab
    for name,i,box,z,it,rf,word,tier,*_ in f['words']:
        a,j=name.rsplit('.w',1);j=int(j)-1
        if a not in corpus('ZL') or a not in regions:continue
        k,w=corpus('ZL')[a]
        lab=k in PHOTOS[scope]
        if not (lab or k.startswith('P')):continue
        if lab and (len(w)!=1 or j):continue
        if j>=len(w) or not w[j] or z!=w[j]:continue
        log['available_'+('L' if lab else 'P')]+=1
        if not box:continue
        x1,y1,x2,y2=box
        if not 0<x2-x1<700 or not 0<y2-y1<300:continue
        if edition!='wide':
            if z!=it:continue
            if lab and cap.get(a)!=z:continue
            if not lab and (a not in corpus('IT') or z not in corpus('IT')[a][1]):continue
        if edition=='stable':
            if not lab and (a not in corpus('ZL+') or z not in corpus('ZL+')[a][1]):continue
            if not lab and (',' in raw()[a]['ZL']):
                from loci import text_fields
                fields,gaps=text_fields(raw()[a]['ZL'],'ZL')
                if ',' in (gaps[j],gaps[j+1]):continue
        row=(a,z,(x1+x2)/2,(y1+y2)/2,y2-y1,box,regions[a],name,','.join(tier))
        (labels if lab else sents).append(row)
    return labels,sents,log


def locations(a,b):
    # Include the competing P locations, even those with no lexical match.
    l=np.array([r[2:4] for r in a]);p=np.array([r[2:4] for r in b])
    dx,dy=abs(l[:,None,:]-p[None,:,:]).transpose(2,0,1)
    r2=dx**2+dy**2
    ranks=np.argsort(np.argsort(r2,kind='stable',axis=1),axis=1,kind='stable')+1
    height=np.median([r[4] for r in b])
    masks=np.stack([(dx<=75)&(dy<=155),(dx<=height)&(dy<=height*2),ranks==1,ranks<=5,dx<=75],axis=-1)
    return dx,dy,ranks,masks,height


def similarity(a,b):
    m=np.array([[(l[1]==p[1],l[1]!=p[1] and close(l[1],p[1])) for p in b] for l in a])
    return np.concatenate([m[:,:,0:1],m[:,:,1:2]],axis=2)


def overlap(box1,box2):
    x,y,u,v=box1;a,b,c,d=box2
    i=max(0,min(u,c)-max(x,a))*max(0,min(v,d)-max(y,b))
    return i/min((u-x)*(v-y),(c-a)*(d-b))


def permutations(weights,categories,rng,n=N):
    # Entry i,j: number of matched pairs if location i receives content j.
    obj=defaultdict(list)
    for i,c in enumerate(categories):obj[c].append(i)
    out=np.zeros((n+1,len(LOC)*2),np.int32)
    for ids in obj.values():
        sub=weights[np.ix_(ids,ids)]
        if not sub.any():continue
        obs=sub[np.arange(len(ids)),np.arange(len(ids))].sum(axis=0)
        out[0]+=obs
        if len(ids)==1 or np.all(sub[0]==sub) or np.all(sub[:,0:1]==sub):
            out[1:]+=obs;continue
        z=np.argsort(rng.random((n,len(ids))),axis=1)
        for i in np.flatnonzero(sub.any(axis=(1,2))):
            out[1:]+=sub[i][z[:,i]]
    return out


def testpage(p,scope,edition,examples,coverage,rng,n=N):
    ls,ps,log=assignable(p,scope,edition)
    if not ls or not ps:
        coverage.append([edition,scope,p,log['available_L'],log['available_P'],len(ls),len(ps),'-',0,0])
        return {}
    dx,dy,ranks,loc,height=locations(ls,ps)
    sim=similarity(ls,ps)
    coverage.append([edition,scope,p,log['available_L'],log['available_P'],len(ls),len(ps),height,
                     int(loc[:,:,0].sum()),int(loc[:,:,1].sum())])
    for i,j in zip(*np.where(sim.any(axis=2))):
        l=ls[i];r=ps[j]
        examples.append([edition,scope,p,l[0],l[1],r[7],r[1],int(sim[i,j,0]),l[2],l[3],r[2],r[3],
                         dx[i,j],dy[i,j],int(ranks[i,j]),round(overlap(l[5],r[5]),4),l[8],r[8],
                         *[int(z) for z in loc[i,j]]])
    weights=np.einsum('ipf,jpk->ijkf',loc.astype(np.int16),sim.astype(np.int16)).reshape(len(ls),len(ls),-1)
    wtext=np.einsum('ipf,ijk->pjkf',loc.astype(np.int16),sim.astype(np.int16)).reshape(len(ps),len(ps),-1)
    result={}
    for name,cat in [('page',lambda r:0),('length',lambda r:len(r[1])//2),
                     ('init',lambda r:r[1][0]),('row',lambda r:r[6]),
                     ('start_length',lambda r:(r[1][0],len(r[1])//2))]:
        result[name]=permutations(weights,[cat(r) for r in ls],rng,n)
    for name,cat in [('line',lambda r:r[0]),('line_initial',lambda r:(r[0],r[1][0]))]:
        result[name]=permutations(wtext,[cat(r) for r in ps],rng,n)
    observed=np.einsum('ipf,ipk->kf',loc.astype(np.int16),sim.astype(np.int16)).ravel()
    assert all(np.array_equal(a[0],observed) for a in result.values())
    return result


def main():
    report=[];examples=[];coverage=[]
    features=list(product(('exact','edit1'),LOC))
    rng=np.random.default_rng(6251790)
    for edition in ('regular','stable','wide'):
        for scope,kinds in PHOTOS.items():
            pages=sorted({a.split('.')[0] for a,(k,w) in corpus('ZL').items() if k in kinds})
            values={}
            for p in pages:
                scores=testpage(p,scope,edition,examples,coverage,rng)
                if scores:values[p]=scores
            for sample in ['all','no99r','no99'] if scope=='plant' else ['all']:
                subset=[p for p in values if sample=='all' or (p!='f99r' if sample=='no99r' else not p.startswith('f99'))]
                for ctrl in values[subset[0]]:
                    z=sum(values[p][ctrl] for p in subset)
                    for (g,f),a in zip(features,z.T):
                        ge=int((a[1:]>=a[0]).sum())
                        report.append([edition,scope,sample,len(subset),ctrl,g,f,int(a[0]),round(float(a[1:].mean()),5),
                                        round(float(a[1:].std()),5),ge,N,round((ge+1)/(N+1),7)])
            print(edition,scope,len(values),flush=True)
    table('placement_hits.tsv','edition section page label text slot word exact lx ly px py dx dy rank overlap l_tier p_tier '+' '.join(LOC),examples)
    table('placement_coverage.tsv','edition section page available_L available_P used_L used_P height column scale',coverage)
    table('placement_test.tsv','edition section sample panels control sim location count mean sd ge n tail',report)


if __name__=='__main__':main()
