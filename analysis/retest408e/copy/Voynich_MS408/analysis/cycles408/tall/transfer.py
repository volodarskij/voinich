"""Estimate hidden letters from both ends of a group, with full-quire holdout."""
from pool import *
@dataclass(frozen=True,slots=True)
class Event:
    id:str;page:str;quire:str;sheet:str;hand:str;pos:int;offset:int;word:str;where:str;first:bool;tag:str;left:str;right:str;agreed:bool
def neutral(s):
    return re.sub('[KTPF]','B',re.sub('[ktpf]','G',s))
def events(ed):
    agree={(r['locus'],int(r[ed+'_group']),r['EVA']) for r in read('aligned_words.tsv')}
    for l in regular(corpus(ed)):
        for j,w in enumerate(l.words):
            if '?' in w:continue
            u=units(w,True)
            for m in re.finditer(r'([pfkt])(e*)(?=[CSaoy])',u):
                c=m[0]
                if c not in ('k','ke','t','te','p','f'):continue
                yield Event(l.id,l.page,l.quire,l.sheet,l.hand,j+1,m.start()+1,w,l.where(j),l.first,c,neutral(u[:m.start()]),neutral(u[m.end():]),(l.id,j+1,w) in agree)
classes={'e':(['ke','te'],['k','t']),'k':(['k'],['t']),'ke':(['ke'],['te']),'p':(['p'],['f'])}
def features(z):
    a,b=z.left,z.right
    return ((1,a[-1:]),(2,b[:1]),(3,a[-1:],b[:1]),(4,a[-2:],b[:2]),(5,a,b))
def train(seq,name):
    a,b=classes[name]
    counts=defaultdict(lambda:[0,0])
    for z in seq:
        if z.tag not in a+b or z.pos==1 or (name!='p' and z.where!='body_inner'):continue
        class_id=int(z.tag in b)
        counts[()][class_id]+=1
        for feat in features(z):
            counts[feat][class_id]+=1
    x,y=counts[()];prior=(x+1)/(x+y+2)
    def score(z):
        f=features(z)
        def step(prev,k):
            a,b=counts.get(f[k],(0,0))
            return (a+8*prev)/(a+b+8)
        p0=(step(prior,0)+step(prior,1))/2
        for k in (2,3,4):p0=step(p0,k)
        return p0
    return score
def predict(seq):
    for q in sorted(set(z.quire for z in seq)):
        src=[z for z in seq if z.quire!=q]
        funcs={n:train(src,n) for n in classes}
        for z in seq:
            if z.quire==q:yield z,{n:f(z) for n,f in funcs.items()}
def ranks(scores):
    """For labelled list x, sum ranks[x] - n1(n1-1)/2 equals number of concordant pairs plus half-ties."""
    d=scores[:,None]-scores[None,:]
    return (d>1e-12).sum(axis=1)+.5*((np.abs(d)<=1e-12).sum(axis=1)-1)
def trials(seq,labels,models):
    a,b=labels
    by=defaultdict(list)
    for z,p in seq:
        if z.tag in a+b:by[z.page].append((z,p))
    for page,obs in by.items():
        first=np.array([z.tag in a for z,p in obs])
        n=len(obs);n1=int(first.sum());n0=n-n1
        if n0*n1==0:continue
        x=np.column_stack([ranks(np.array([p[m] for z,p in obs])) for m in models])
        y=x[first,:].sum(axis=0)-n1*(n1-1)/2
        assert np.all((0<=y)&(y<=n1*n0))
        yield obs[0][0],n1,n0,x,y
def totals(rows,qi,m):
    qp=np.zeros(len(qi));qw=np.zeros(len(qi));wp=[]
    for z,n1,n0,x,y in rows:
        k=qi.index(z.quire)
        qp[k]+=n1*n0;qw[k]+=y[m]
        wp.append(y[m]/(n1*n0))
    n=qp.sum()
    if not n:return [0,0,0,0]+['']*7
    g=draws(len(qi))
    d=(g*qp).sum(axis=1);s=(g*qw).sum(axis=1)
    lo,hi=np.quantile(s/d,[.005,.995]) if d.min()>0 else ('','')
    no=[q!='T' for q in qi]
    nop=qp[no].sum()
    return [int(np.sum(qp>0)),len(wp),n,qw.sum(),qw.sum()/n,lo,hi,float(np.mean(wp)),qw[no].sum()/nop if nop else '',signs(qw-.5*qp),signs(.5*qp-qw)]
def null(rows,edition,contrast,reps=4999):
    if not rows:return []
    rng=np.random.default_rng(411841)
    n=sum(n1*n0 for _,n1,n0,_,_ in rows)
    perm=np.zeros((reps+1,rows[0][-2].shape[1]))
    for z,n1,n0,x,y in rows:
        sel=np.argsort(rng.random((reps,n1+n0)),axis=1)[:,:n1]
        perm[1:]+=np.sum(x[sel],axis=1)-n1*(n1-1)/2
        perm[0]+=y
    dist=np.abs(perm/n-.5)
    mx=dist.max(axis=1)
    return [[edition,contrast,m,reps,n,perm[0,k]/n,np.mean(dist[:,k]>=dist[0,k]),np.mean(mx>=dist[0,k]),np.quantile(mx,.99)] for k,m in enumerate(['k','ke'])]
def run():
    full=[];summary=[];panels=[];tests=[]
    for ed in FILES:
        seq=list(predict(list(events(ed))))
        full.extend([ed,z.id,z.quire,z.sheet,z.hand,z.pos,z.offset,z.word,z.where,int(z.first),z.tag,z.left,z.right,int(z.agreed),int(z.quire not in PILOT),*probs.values()] for z,probs in seq)
        hold=[(z,p) for z,p in seq if z.quire not in PILOT]
        qs=sorted(set(l.quire for l in regular(corpus(ed)) if l.quire not in PILOT))
        for source in ('top_inner','top_first','body_inner','body_first','agreed','first_line','other_top','same_ch','outside_ch','no_left','left'):
            def take(z):
                if source=='agreed':return z.agreed and z.where=='top_inner'
                if source=='first_line':return z.first and z.pos>1
                if source=='other_top':return not z.first and z.where=='top_inner'
                if source in ('same_ch','outside_ch'):return z.where=='top_inner' and (z.right[0]=='C')==(source=='same_ch')
                if source in ('no_left','left'):return z.where=='top_inner' and bool(z.left)==(source=='left')
                return z.where==source
            sel=[v for v in hold if take(v[0])]
            for label,models in [('p',['k','ke','p']),('e',['e']),('k',['k','ke','p']),('ke',['k','ke','p']),('p_vs_k',['e']),('p_vs_ke',['e'])]:
                labels=classes[label] if label in classes else (['p','f'],['k','t'] if label=='p_vs_k' else ['ke','te'])
                rows=list(trials(sel,labels,models))
                cnt=[sum(z.tag in v for z,p in sel) for v in labels]
                for i,m in enumerate(models):
                    summary.append([ed,source,label,m,*cnt,*totals(rows,qs,i)])
                if source in ('top_inner','body_inner'):
                    for z,n1,n0,x,y in rows:
                        for m,v in zip(models,y):
                            panels.append([ed,source,label,m,z.quire,z.page,n1,n0,n1*n0,v,v/(n1*n0)])
                if source=='top_inner' and label in ('p','k','ke'):
                    tests.extend(null(rows,ed,label))
    tbl('scores','edition locus quire sheet hand position offset EVA place page_start tag left right agree held e k ke p',full)
    tbl('transfer','edition selection hidden by ones zeros quires pages pairs wins fraction low005 high995 equal_pages noT sign_greater sign_less',summary)
    tbl('panels','edition selection hidden by quire page ones zeros pairs wins fraction',panels)
    tbl('null','edition hidden by reps pairs fraction p_single p_max radius99',tests)
    for row in summary:
        if row[1]=='top_inner':print(' '.join(str(x) if not isinstance(x,float) else '%.4g'%x for x in row[:14]))
if __name__=='__main__':run()
