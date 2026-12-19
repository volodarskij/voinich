"""Lossless toggling preserves the last character, so the same operation is its inverse."""
from binary import *
def change(words,cuts,method='xor'):
    out=list(words)
    for i,c in enumerate(cuts):
        x,y=words[i:i+2]
        if c!='.' or not x or not y:continue
        d=label(x,y)
        if not d or d[0] not in 'QD':continue
        f,stem,bit,pred=d
        if method=='xor':
            out[i+1]=decode(x,f,stem,bit)
        elif method=='lossy':
            out[i+1]=stem
        else:raise ValueError(method)
    return out
def run():
    report=[];books=[];rings=[]
    for ed in ('ZL','IT'):
        rr=read(ed)
        for method in ('raw','xor','lossy'):
            stats=defaultdict(Counter)
            circles=defaultdict(set)
            for r in rr:
                w=r.words if method=='raw' else change(r.words,r.cuts,method)
                if method=='xor':
                    assert change(w,r.cuts)==r.words,(r.name,w,r.words)
                if r.kind=='Cc' and r.ill=='Z':circles[r.p].update(x for x in w if x)
                if r.kind not in ('P0','P1'):continue
                if method=='xor':books.append(dict(view=ed,locus=r.name,orig=' '.join(s or '?' for s in r.words),changed=' '.join(s or '?' for s in w),cuts=' '.join(r.cuts)))
                for zone in ['all',('T' if r.q=='T' else r.lang+'-other')]:
                    stats[zone].update(x for x in w if x)
            for zone,d in stats.items():
                n=d.total()
                h=math.log2(n)-sum(k*math.log2(k) for k in d.values())/n
                report.append(dict(view=ed,method=method,zone=zone,n=n,types=len(d),single=sum(k==1 for k in d.values()),bits=round(h,6)))
            for p,q in zip(circles,list(circles)[1:]):
                common=(circles[p]&circles[q])-set().union(*(s for k,s in circles.items() if k not in (p,q)))
                rings.append(dict(view=ed,method=method,a=p,b=q,n=len(common),exclusive=' '.join(sorted(common))))
    write(B/'changed.tsv',books);write(B/'transform.tsv',report);write(B/'zodiac.tsv',rings)
if __name__=='__main__':run()
