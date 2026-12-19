"""Exploratory exact controls for the registered r+a contact. These do not replace the six primary tests."""
from confirm import *
def observations(rows):
    out=[]
    for p,block in groupby(rows,lambda r:r.p):
        d=fol(p)
        lines={l[0]:(l[4][4] if l[4] else None,[]) for l in d['lines']}
        for w in d['words']:lines[d['lines'][w[1]][0]][1].append(w)
        for r in block:
            xh,ws=lines.get(r.name,(None,[]))
            for i,w in enumerate(r.words[:-1]):
                f,s=parse(w)
                if s<0:continue
                other=r.words[i+1];clear=r.cuts[i]=='.' and bool(other)
                gap=-999;agree=False
                if xh and len(ws)==len(r.words) and ws[i][3]==w and ws[i+1][3]==other:
                    a,b=ws[i],ws[i+1]
                    agree=bool(a[4]==w and b[4]==other)
                    if a[8] and b[8]:gap=(b[8][0]-a[8][2])/xh
                out.append(dict(p=p,bif=d['bifolio'],hand=r.hand,first=i==0,head=f,suf=S[s],positive=s in [1,5],
                                target=clear and other.startswith('a'),clear=clear,agree=agree,gap=gap,
                                name=r.name,index=i+1,left=w,right=other,sep=r.cuts[i]))
    return out

def exact_contact(items):
    g=defaultdict(list)
    for x in items:g[x['p'],x['first'],x['head']].append((x['positive'],x['target']))
    n=positive=affected=hits=0;null=np.ones(1)
    for v in g.values():
        u=len(v);a,b=map(sum,zip(*v))
        n+=u;positive+=a;affected+=b;hits+=sum(x and y for x,y in v)
        null=np.convolve(null,np.array([comb(a,k)*comb(u-a,b-k)/comb(u,b) for k in range(min(a,b)+1)]))
    x=np.arange(len(null))
    def tail(beta):
        w=null*np.exp((x-x.max())*beta if beta>=0 else x*beta)
        return w[hits:].sum()/w.sum()
    lo,hi=-5.,5.
    for _ in range(60):
        b=(lo+hi)/2
        if tail(b)>.05:hi=b
        else:lo=b
    return dict(n=n,positive=positive,target=affected,hits=hits,expected=float(null@x),p=tail(0),lower95=np.exp(lo) if lo>-4.999 else 0)

if __name__=='__main__':
    items=observations(data(False)); tests=[]
    write('contacts-a.tsv',[x for x in items if x['head']=='d' and x['target']])
    for label,subset in [('d',[x for x in items if x['head']=='d']),('other',[x for x in items if x['head']!='d'])]:
        bifs=sorted(set(x['bif'] for x in subset if x['target']))
        for title,sub in [('base',subset),('clear',[x for x in subset if x['clear']]),('agree-with-IT',[x for x in subset if x['clear'] and x['agree']]),('gap1',[x for x in subset if x['clear'] and x['gap']>=1]),('gap1.5',[x for x in subset if x['clear'] and x['gap']>=1.5]),('no-T',[x for x in subset if x['bif'][0]!='T'])]+[('except-'+b,[x for x in subset if x['bif']!=b]) for b in bifs]:
            tests.append(dict(group=label,set=title,**exact_contact(sub)))
    write('contact-exact.tsv',tests)
