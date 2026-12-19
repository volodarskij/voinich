"""Exploratory conditioning on the last stem sign or two-sign sequence itself."""
from suffix import *
def score(rows,tag,t):
    targets=[r for r in rows if r.c==t and r.end]
    result=[]
    for backoff in [(),('in','iin','run')]:
        predict=fit(rows,targets,classes,prior_extra=backoff,levels=True)
        x=np.zeros((3,len(targets),len(comp)))
        for q in sorted({r.q for r in targets}):
            ids=np.array([r.q==q for r in targets])
            p=predict(q)[:,ids,:]
            x[:,ids,:]=np.log2(p[:,:,[classes.index(c) for c in comp]]/p[:,:,0,None])
        for suff in ['','a','o','i','ai','ii']:
            ix=np.array([r.stem.endswith(suff) for r in targets])
            eligible=[c for c in comp if sum(1 for r in rows if r.c==c and r.end and r.stem.endswith(suff))>=20]
            for group in ['ALL','nonT','equal_q']:
                mask=ix&(np.array([r.q!='T' for r in targets]) if group=='nonT' else True)
                if not mask.any():continue
                q_id=np.array([r.q for r in targets])[mask]
                a=x[len(suff):,mask,:].sum(0)
                if group=='equal_q':
                    a=np.stack([a[q_id==q].mean(0) for q in sorted(set(q_id))])
                u=a.mean(0)
                scores={c:u[i] if c in eligible else None for i,c in enumerate(comp)}
                leader=max(eligible,key=scores.get) if len(eligible)>1 else 'insufficient'
                result.append(dict(dataset=tag,backoff='expanded' if backoff else 'original',
                              suffix=suff or '*',group=group,count=int(mask.sum()),quires=len(set(q_id)),
                              winner=leader,**scores))
    return result
def main():
    out=[]
    for label,book,join in [('ZL','ZL',False),('IT','IT',False),('ZLjoin','ZL',True)]:
        rows=list(expand(tokens(book,join)))
        out+=score(rows,label,'m')
    rows=list(expand(tokens()))
    for i,c in enumerate(comp):
        masked=sim(rows,c,900+i)
        out+=score(masked,'sim_'+c,'hidden')
    write(HERE/'conditional.tsv',out)
if __name__=='__main__':main()
