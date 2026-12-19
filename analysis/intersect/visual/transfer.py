"""Cross-domain scores, with bifolio holdouts, exact nulls and fixed test families."""
from collections import Counter, defaultdict
from itertools import combinations
import numpy as np
from merge import corpus, info, save, single_labels, objects, herbs

RULES=('exact','qo','last3')
def family(w,rule):
    if rule=='qo' and w.startswith('qo'):return w[1:]
    if rule=='last3':return w[-3:]
    return w

def prose(mode):
    pwords=defaultdict(list)
    for k,(t,ws) in corpus(mode).items():
        if t.startswith('P'):pwords[k.split('.')[0]].extend(w for w in ws if w)
    return pwords

def section(mode,rule,labels,words):
    # All 252 assignments are used for joint diagnostic, 126 with held-out
    # M_i initially in B for the planned individual estimates.
    pp=defaultdict(list)
    for p,ws in words.items():
        meta=info(p)
        if meta['hand']=='2' and meta['language']=='B' and meta['section'] in ('H','B'):
            pp[meta['bifolio']].extend(family(w,rule) for w in ws)
    sheets=sorted(pp)
    assert len(sheets)==10 and sheets[-5:]==['M1','M2','M3','M4','M5']
    labs=[(info(p)['bifolio'],k,t,w) for p,k,t,w in labels if t in ('Ln','Lt','Lc','Lf')]
    terms=[family(w,rule) for b,k,t,w in labs]
    counter=[Counter(pp[b]) for b in sheets]
    D=np.array([[c[w] for w in terms] for c in counter],float)
    nt=np.array([len(pp[b]) for b in sheets],float)
    blocks=sorted({b for b,k,t,w in labs if t in ('Lc','Lf')})
    allocations=np.array([[float(j in s) for j in range(10)] for s in combinations(range(10),5)])[::-1]
    assert np.array_equal(allocations[0],np.r_[np.zeros(5),np.ones(5)])
    fold_scores=[]; rows=[]; details=[]; pairs=[]; per_block=defaultdict(list)
    for j in range(5,10):
        b=sheets[j]
        A=allocations.copy(); B=1-A
        A[:,j]=B[:,j]=0
        x,y=A@D,B@D
        nx,ny=A@nt,B@nt
        fraction=(nx/(nx+ny))[:,None]
        z=(x-(x+y)*fraction)/(x+y+2.)
        for i,(sh,k,t,w) in enumerate(labs):
            if sh==b or sh in blocks:
                details.append((mode,rule,b,sh,k,t,w,terms[i],int(x[0,i]),int(nx[0]),int(y[0,i]),int(ny[0]),round(z[0,i],7)))
        scores=[]; covered=0; count=0; ties=0
        for g in blocks:
            ij=[(i,u) for i,(sh,k,t,w) in enumerate(labs) if sh==b
                for u,(other,_,_,v) in enumerate(labs) if other==g and len(w)==len(v)]
            if not ij:continue
            i,u=np.array(ij).T
            differences=z[:,i]-z[:,u]
            acc=0.5+0.5*np.sign(np.round(differences,12))
            count+=len(i)
            covered+=np.sum((x[0,i]+x[0,u]+y[0,i]+y[0,u])>0)
            ties+=np.sum(acc[0]==0.5)
            scores.append(acc.mean(axis=1));per_block[g].append(scores[-1])
            pairs.append((mode,rule,b,g,len(ij),int((acc[0]==1).sum()),int((acc[0]==.5).sum()),round(scores[-1][0],6)))
        delta=np.mean(scores,axis=0)
        fold_scores.append(delta)
        null=delta[allocations[:,j]==1]
        rows.append((mode,rule,b,count,covered,ties,round(delta[0],6),round(null.mean(),6),len(null),
                     round(np.mean(null>=delta[0]-1e-10),6)))
    for title,tests in [('ALL',fold_scores),*sorted(per_block.items())]:
        val=np.mean(tests,axis=0)
        rows.append((mode,rule,title,*[sum(r[i] for r in rows[:5]) if title=='ALL' else '' for i in [3,4,5]],
                     round(val[0],6),round(val.mean(),6),len(val),round(np.mean(val>=val[0]-1e-10),6)))
    return rows,details,pairs

def seed(labels,objects_map,trait,rule):
    yes=[];no=[]
    for p,k,t,w in labels:
        if t!='Lf' or k not in objects_map:continue
        row=objects_map[k]
        if not row['certain'] or row['kind'] not in 'RML':continue
        is_root=row['kind'] in 'RM'
        is_leaf=row['kind'] in 'LM'
        if trait=='root': a,b=is_root,False
        if trait=='sides':a,b=is_leaf,False
        if trait=='sides_contrast':a,b=is_leaf,not is_leaf
        if trait=='root_contrast':
            a,b=is_root and row.get('split')==1,is_root and row.get('split')==0
        if a:yes.append((p,k,w,family(w,rule)))
        if b:no.append((p,k,w,family(w,rule)))
    return yes,no

def score_key(yes,no):
    a=Counter(r[-1] for r in yes); b=Counter(r[-1] for r in no)
    # Distinct unweighted seed set for the two broad groups. For contrast
    # each side contributes unit mass across observations.
    if not b:return {w:1.0 for w in a}
    return {w:a[w]/len(yes)-b[w]/len(no) for w in sorted(set(a)|set(b))}

def paired(scores,tags,pages,seed=42381,N=19999):
    rng=np.random.default_rng(seed)
    blocks=defaultdict(list)
    for p in pages:blocks[info(p)['bifolio']].append(p)
    rows=[]
    for sheet,panel in sorted(blocks.items()):
        y=np.array([tags[p] for p in panel]); s=np.array([scores[p] for p in panel])
        if y.min()==y.max():continue
        perms=np.vstack([np.arange(len(s)),np.argsort(rng.random((N,len(s))),axis=1)])
        ranks=.5+.5*np.sign(np.round(s[:,None]-s[None,:],12))
        # Sum wins against all candidates, subtract ties and both directions
        # internal to target class. Denominator fixed under permutations.
        n=int(y.sum()); m=len(y)-n
        a=((y[perms]*ranks.sum(axis=1)).sum(axis=1)-n*n/2)/(n*m)
        assert np.isclose(a[0],ranks[y==1][:,y==0].mean())
        rows.append((sheet,n*m,int((ranks[y==1][:,y==0]==.5).sum()),a))
    return rows

def project(mode,rule,trait,labels,herb,objs,words):
    f=trait.split('_')[0]
    yes,no=seed(labels,objs,trait,rule)
    wt=score_key(yes,no)
    pages=sorted(p for p,r in herb.items() if f in r and p in words and words[p] and info(p)['quire'] not in ('O','S'))
    forecasts={}; tags={}; out=[];seeds=[]
    for y,ls in ((1,yes),(0,no)):
        for p,k,w,v in ls:seeds.append((rule,trait,y,k,w,v,round(wt[v],7)))
    for p in pages:
        tags[p]=herb[p][f]
        match=[w for w in words[p] if family(w,rule) in wt]
        value=sum(wt.get(family(w,rule),0.0) for w in match)/len(words[p])
        forecasts[p]=value
        out.append((mode,rule,trait,p,info(p)['bifolio'],tags[p],len(words[p]),len(match),round(value,9),' '.join(match)))
    rows=paired(forecasts,tags,pages)
    result=[]
    for group in ['ALL','A-G','H,Q',*sorted(set(s[:1] for s,_,_,_ in rows))]:
        use=[r for r in rows if group=='ALL' or (group=='A-G' and r[0][0] in 'ABCDEFG') or
             (group=='H,Q' and r[0][0] in 'HQ') or group==r[0][0]]
        if not use:continue
        vals=np.mean([r[3] for r in use],axis=0)
        p=np.mean(vals>=vals[0]-1e-10)
        result.append((mode,rule,trait,group,len(yes),len(no),len(wt),len(use),sum(r[1] for r in use),
                       sum(r[2] for r in use),round(vals[0],6),round(vals.mean(),6),round(p,6),
                       round(min(1.,p*12),6) if group=='ALL' else ''))
    return result,out,seeds

def run():
    labels=list(single_labels(1,'')); herb=herbs();objs=objects()
    s=[];d=[];b=[]; r=[];o=[];z=[]
    for mode in ('ZL','IT','ZL+'):
        words=prose(mode)
        for rule in RULES:
            a,c,t=section(mode,rule,labels,words)
            s.extend(a);d.extend(c);b.extend(t)
            for trait in ('root','sides','root_contrast','sides_contrast'):
                a,c,t=project(mode,rule,trait,labels,herb,objs,words)
                r.extend(a);o.extend(c)
                if mode=='ZL':z.extend(t)
    save('section.tsv','mode rule held pairs covered ties accuracy mean_null permutations p',s)
    save('projections.tsv','mode rule held label_sheet line kind word family n_bath total_bath n_herb total_herb score',d)
    save('splits.tsv','mode rule bath_sheet plant_sheet pairs wins ties accuracy',b)
    save('traits.tsv','mode rule criterion test_group yes_labels no_labels families sheets pairs ties accuracy mean_null p p12',r)
    save('plant_scores.tsv','mode rule criterion page sheet observed P hits score matches',o)
    save('seeds.tsv','rule criterion class line word family weight',z)

if __name__=='__main__':run()
