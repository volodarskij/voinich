"""Reversible local coding experiment. All re-sorting uses only metadata or features left visible."""
from base import *
from source import fol,write
from functools import lru_cache

@lru_cache(None)
def sheet(p):return fol(p)['bifolio'] or p
def label(x,y):
    if re.fullmatch('q?o.+',y):
        b=y.startswith('q')
        rem=y[int(b):]
        return ('Q' if rem[1] in 'kt' else 'O'),rem,int(b),int(x.endswith('y'))
    if re.fullmatch('d?a.+',y):
        b=y.startswith('d')
        return 'D',y[int(b):],int(b),int(x[-1] not in 'rs')
    if re.fullmatch('[cs]h.+',y):
        return 'H',y[2:],int(y[0]=='s'),int(x[-1]=='r')
def decode(x,family,base,e):
    if family in ('Q','O'):return 'q'*(x.endswith('y')^e)+base
    if family=='D':return 'd'*((x[-1] not in 'rs')^e)+base
    if family=='H':return ('sh' if x.endswith('r')^e else 'ch')+base
    raise ValueError(family)
@dataclass
class Obs:
    q:str
    sheet:str
    p:str
    line:int
    i:int
    where:str
    left:str
    word:str
    key:str
    family:str
    stem:str
    bit:int
    pred:int
    @property
    def group(self):return self.p,self.key,self.stem
    @property
    def err(self):return int(self.pred!=self.bit)
def bookrows(view):
    if view=='agree':
        rr={r.name:r for r in rows('IT')}
        return [r for r in rows() if r.name in rr and r.words==rr[r.name].words and r.cuts==rr[r.name].cuts and all(r.words)]
    return rows('IT' if view=='IT' else 'ZL',view=='join')
def obs(rr):
    for r,i,x,y in edges(rr,True):
        kind=label(x,y)
        if not kind:continue
        family,stem,b,p=kind
        assert decode(x,family,stem,b^p)==y
        yield Obs(r.q,sheet(r.p),r.p,r.line,i,addr(r,i+1),x,y,str(int(i==0))+str(int(i+1==len(r.cuts))),family,stem,b,p)
def groupby(v,key):
    d=defaultdict(list)
    for t in v:d[key(t)].append(t)
    return d

@lru_cache(None)
def hg(n,r,b):
    # distribution of number of hits among r items predicted positive
    d=np.zeros(min(r,b)+1)
    for k in range(max(0,b+r-n),min(r,b)+1):
        d[k]=math.comb(r,k)*math.comb(n-r,b-k)/math.comb(n,b)
    return d
def conditional(v,flip=False,key=lambda t:t.group, simulated=None):
    distr=np.ones(1)
    amt=actual=total=nm=0
    for g,items in groupby(v,key).items():
        n=len(items);r=sum(t.pred for t in items)
        if n==r or not r:continue
        bits=[(t.err if flip else t.bit) if simulated is None else simulated[t.where]^int(flip and t.pred) for t in items]
        b=sum(bits)
        if b==0 or b==n:continue
        nm+=1;amt+=n
        actual+=sum(t.pred*j for t,j in zip(items,bits))
        total+=r*b/n
        distr=np.convolve(distr,hg(n,r,b))
    assert abs(distr.sum()-1)<1e-8
    tail=min(1.,2*min(distr[:actual+1].sum(),distr[actual:].sum())) if flip else distr[actual:].sum()
    return dict(nvar=amt,groups=nm,hit=actual,expected=round(total,4),p='%.8g'%tail)
def frequent(train,test):
    tr=groupby(train,lambda z:z.stem)
    n=sum(t.bit for t in train)
    p0=n/len(train)
    local=groupby(test,lambda z:(z.p,z.stem))
    for t in test:
        a=tr[t.stem]
        b=[z for z in local[t.p,t.stem] if z.line!=t.line]
        p=(sum(z.bit for z in a)+p0)/(len(a)+1)
        p2=(sum(z.bit for z in b)+3*p)/(len(b)+3)
        t.pilot=int(p>.5)
        t.local=int(p2>.5)
        t.new=int(not a)
def counts(view,fam,sub,v):
    d=dict(view=view,family=fam,subset=sub,n=len(v))
    for i in [0,1]:
        for j in [0,1]:d['pred%d_obs%d'%(i,j)]=sum((t.pred,t.bit)==(i,j) for t in v)
    a=groupby(v,lambda t:t.bit)
    for k in ['pred','pilot','local']:
        d[k]=sum(getattr(t,k)==t.bit for t in v)
        d[k+'_bal']=round(np.mean([sum(getattr(t,k)==b for t in w)/len(w) for b,w in a.items()]),5) if len(a)==2 else ''
    d.update(conditional(v))
    d.update({'xor_'+k:z for k,z in conditional(v,True).items()})
    return d
def data(view):
    rr=bookrows(view)
    test=list(obs([r for r in rr if r.q=='T']))
    train=list(obs([r for r in rr if r.q!='T' and r.lang=='B']))
    for f in 'QDOH':
        u=[t for t in test if t.family==f]
        a=[t for t in train if t.family==f]
        frequent(a,u)
        yield f,a,u
if __name__=='__main__':
    allstats=[];records=[]
    for view in ['ZL','IT','join','agree']:
        for f,a,u in data(view):
            g=groupby(u,lambda t:t.sheet)
            for k,v in [('all',u),('new',[t for t in u if t.new]),('even',[t for t in u if not t.i%2]),('odd',[t for t in u if t.i%2]),*sorted(g.items())]:
                if v:allstats.append(counts(view,f,k,v))
            for t in u:records.append(dict(view=view,**vars(t),error=t.err))
    write(B/'matches.tsv',allstats)
    write(B/'observations.tsv',records)
