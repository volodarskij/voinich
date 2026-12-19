"""Hierarchical alphabet (family, variant). Contributions add by the probability chain rule."""
from binary import *
def event(x,y):
    desc=label(x,y)
    return (desc[0],str(desc[2])) if desc else ('*'+onset(y),'-')
def charts(rr,level):
    c=Counter();n=Counter()
    for r,i,x,y in edges(rr,True):
        f,z=event(x,y)
        for k in ('*',x[-1]):
            if level=='family':
                n[k]+=1;c[k,f]+=1
            else:
                n[k,f]+=1;c[k,f,z]+=1
    return c,n
def measure(a,b,name,view):
    c,n=charts(a,'family');d,l=charts(a,'bit')
    terms=Counter();hits=Counter()
    for r,i,x,y in edges(b,True):
        v=x[-1];f,z=event(x,y)
        base=(c['*',f]+.5)/(n['*']+30*.5)
        p=(c[v,f]+30*base)/(n[v]+30)
        terms['family']+=math.log2(p/base)
        hits['family']+=1
        if z=='-':continue
        base=(d['*',f,z]+.5)/(l['*',f]+1)
        p=(d[v,f,z]+10*base)/(l[v,f]+10)
        terms[f]+=math.log2(p/base)
        hits[f]+=1
    for k in ('family','Q','D','H','O','total'):
        gain=terms.total() if k=='total' else terms[k]
        m=hits['family' if k=='total' else k]
        yield dict(view=view,train=name,step=k,n=m,gain_bits=round(gain,4),bits_per_case=round(gain/m,5),per_edge=round(gain/hits['family'],5))
def run():
    out=[]
    for view in ('ZL','IT','join','agree'):
        rr=bookrows(view)
        b=[r for r in rr if r.q=='T']
        for k,a in [('otherB',[r for r in rr if r.q!='T' and r.lang=='B']),('M',[r for r in rr if r.q=='M']),('otherA',[r for r in rr if r.lang=='A'])]:
            out.extend(measure(a,b,k,view))
    write(B/'shares.tsv',out)
if __name__=='__main__':run()
