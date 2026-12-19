"""Enumerate the conditional alternatives for two neighbouring pairs and one edit."""
from cross import *
def similarity(data):
    nvals=Counter(data)
    return [len(data),*[sum(v for k,v in nvals.items() if k>=j) for j in (3,4,6)],max(data,default=None)]
def nearby():
    pgs=pages('IT')
    rng=random.Random(632812)
    samples=[];results=[];perms=[]
    unique={}
    observed=pgs['f108r'];top46,base47,top48,base49=[l for a,l in observed[-5:-1]]
    selected=slice_pair(top48,base49)
    assert selected[-26:]=='ekoqyde'*3+'hclto'
    for scope in ('page','quire'):
        blocks=[(p,a,b,u,z) for p,ls in pgs.items() for i,((a,u),(b,z)) in enumerate(zip(ls,ls[1:]),1)
                if i%2==0 and a.q=='T' and (scope=='quire' or p=='f108r')]
        possible=[];actual=[];distr=[]
        for p,a,b,u,z in blocks:
            if a.name=='f108r.48':continue
            t=slice_pair(u,z)
            n=window(t,BIB[26:])
            actual.append(n)
            possible.append(a.name)
            samples.append((scope,a.name,b.name,n,t[:16],prior.read(t[:16]),int(b.end)))
        # Every position for the selected pair is equiprobable. Position zero has no prior.
        results.append((scope,'all_predecessors',*similarity(actual)))
        results.append((scope,'block_order',*similarity(actual+[0])))
        results.append((scope,'paragraph_end',*similarity([e[3] for e in samples if e[0]==scope and e[-1]])))
        perm=[]
        for trial in range(19999):
            # Only the immediate predecessor affects the event. The absent case occurs with probability 1/N.
            j=rng.randrange(len(blocks))
            n=actual[j] if j<len(actual) else 0
            perm.append(n)
        results.append((scope,'random19999',*similarity(perm)))
        # All eligible reassignments of two distinct upper rows from the same pool.
        uppers=[(r.name,l) for p,ls in pgs.items() for r,l in ls if r.q=='T' and (scope=='quire' or p=='f108r') and r.name not in ('f108r.47','f108r.49')]
        for same_len in (0,1):
            t1={name:window(slice_pair(u,base47),BIB[26:]) for name,u in uppers if not same_len or len(u)==len(top46)}
            t2={}
            for name,u in uppers:
                if len(u)<5 or not all(u[:5]) or (same_len and len(u)!=len(top48)):continue
                bits=[prior.cut(x,y) for x,y in zip(u[:5],base49[:5])]
                if len(bits[4])<4:continue
                q=(''.join(bits[:4])+bits[4][:4])[::-1]
                if q==selected[-26:]:t2[name]=q
            count=sum(1 for name,u in uppers if (not same_len or len(u)==len(top48)))
            denom=len(t1)*count-sum(1 for name,u in uppers if name in t1 and (not same_len or len(u)==len(top48)))
            nvals=[n for u,n in t1.items() for b in t2 if b!=u]
            perms.append([scope,'same_size' if same_len else 'any',len(t1),count,len(t2),denom,*similarity(nvals)])
    tsv(B/'predecessors.tsv','scope top bottom matched eva projection paragraph_end',samples)
    tsv(B/'conditional.tsv','scope event n at3 at4 at6 best',results)
    tsv(B/'top_rows.tsv','scope pool choices46 choices48 give26 pairs at26 at29 at30 at32 best_tail',perms)
def one_edit(s,target,code):
    yield ('none',0,'','',window_key(s,target,code))
    for j in range(len(target)):
        yield ('skip',j+1,s[j],'-',window_key(s[:j]+s[j+1:],target,code))
        for c in ABC:
            if s[j]!=c:yield ('replace',j+1,s[j],c,window_key(s[:j]+c+s[j+1:],target,code))
            yield ('add',j+1,'-',c,window_key(s[:j]+c+s[j:],target,code))
def window_key(s,t,key):
    return prior.compatible(s,t,key)
def single():
    corrections=[];stat=[]
    for v in ('IT','ZL','ZL+'):
        for method in ('paired','all','direct'):
            s=next(s[loc.index('f108r.49:5.4'):] for p,s,loc in lines(v,method=method) if 'f108r.49:5.4' in loc)
            for tag,t in (('mass',MASS),('revelation',BIB)):
                for name,k in (('free',{}),('ten',BASEKEY),('eleven',dict(BASEKEY,s='e'))):
                    allm=list(one_edit(s,t,k))
                    top=max(r[-1] for r in allm)
                    winners=[r for r in allm if r[-1]==top]
                    stat.append((v,method,tag,name,allm[0][-1],top,len(winners),t[:top],t[top:top+1]))
                    for r in winners:corrections.append([v,method,tag,name,*r])
    tsv(B/'single.tsv','edition channel target key exact best ways read next',stat)
    tsv(B/'corrections.tsv','edition channel target key operation position old new best',corrections)
if __name__=='__main__':nearby();single()
