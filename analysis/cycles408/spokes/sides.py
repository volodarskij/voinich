"""Evaluate the two predictions on other circles. Direction test on equally weighted
panels with a count-preserving exact randomization. Terminal match distribution by
enumerating all possible sets of forced matching edges, then binomial inversion.
"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from core import data,flat,write,read,FILES,defaultdict,Counter,re
from itertools import product,combinations
from fractions import Fraction as F
from math import comb,factorial,prod

def table(name,head,rows):
    write(HERE/(name+'.tsv'),head,[[float(v) if isinstance(v,F) else v for v in x] for x in rows])
def series(ed):
    d=defaultdict(list)
    for k,(a,b,c) in data(ed).items():
        if a in ('Ri','Ro'):d[k.split('.')[0]].append((int(k.split('.')[1]),a,c,b))
    return {p:sorted(rs) for p,rs in d.items()}
def ends(entry,comma):
    parts=[w for w in re.split(r'[.,]' if comma else '[.]',entry.replace(',','' if not comma else ',')) if w]
    if len(parts)<2 or any(w[0]=='?' for w in (parts[0],parts[-1])):return []
    return [parts[0],parts[-1]]
def observed(w,key):return int(any(w.startswith(x) for x in key.split('+')))
def vote(cols):
    D=[F(a-b,len(c)) for a,b,c,label in cols]
    labels=[label=='Ri' for a,b,c,label in cols]
    n=len(labels);k=sum(labels)
    si=sum(v for v,ok in zip(D,labels) if ok);so=sum(D)-si
    terms=[sum(c) for c in combinations(D,k)]
    ge=sum(x>=si for x in terms)
    return [n,k,si/k,so/(n-k),si/k-so/(n-k),sum((v>0 if h else v<0) for v,h in zip(D,labels)),D.count(0),ge,len(terms),F(ge,len(terms))]
def side(ed,comma,key):
    detail=[];summary=[];cols={}
    for pg,seq in series(ed).items():
        counts=defaultdict(list)
        for nr,d,s,b in seq:
            u=ends(s,comma)
            if u:counts[d].append(tuple(observed(w,key) for w in u))
        for d in set(t[1] for t in seq):
            c=counts[d];a=sum(v for v,w in c);b=sum(w for v,w in c)
            test=len(c)>=3 and pg!='f67v2'
            detail.append([ed,comma,key,pg,d,len(c),a,b,F(a-b,len(c)) if c else '',sum(i==1 and j==0 for i,j in c),sum(i==0 and j==1 for i,j in c),int(test)])
            if test:
                assert pg not in cols
                cols[pg]=a,b,c,d
    for omit in ['-']+list(cols):
        summary.append([ed,comma,key,omit,*vote([r for pg,r in cols.items() if pg!=omit])])
    return sorted(detail),summary
def series_table():
    out=[]
    for ed in FILES:
        for pg,seq in series(ed).items():
            for n,d,s,b in seq:
                row=[ed,pg,n,d,b.replace('.',' '),s]
                for split in [False,True]:
                    z=ends(s,split)
                    row+=(list(z if d=='Ri' else z[::-1]) if z else ['',''])
                row+=[flat(s)[-1]]
                out.append(row)
    table('directions','edition panel id type original normalized outer inner outer_split inner_split end',out)

def conv(x,y):
    result=[0]*(len(x)+len(y)-1)
    for i,a in enumerate(x):
        for j,b in enumerate(y):result[i+j]+=a*b
    return result
def npairs(n,j):
    """Ways to place j disjoint unordered pairs on n labelled positions."""
    return factorial(n)//(factorial(n-2*j)*2**j*factorial(j))
def match_dist(chars):
    assert len(chars)%2==0
    n=len(chars);poly=[1]
    for v,m in Counter(chars).items():
        if v!='?':poly=conv(poly,[npairs(m,k) for k in range(m//2+1)])
    out=[0]*(n//2+1)
    for j in range(len(poly)-1,-1,-1):
        nb=poly[j]*npairs(n-2*j,n//2-j)
        out[j]=nb-sum(comb(i,j)*out[i] for i in range(j+1,len(out)))
    assert min(out)>=0 and sum(out)==npairs(n,n//2)
    return out
def measure(chars):
    m=len(chars)//2
    return sum(a==b!='?' for a,b in zip(chars[:m],chars[m:]))
def moments(scores):
    count,s=0,[1]
    for key,(c,l) in scores.items():
        count+=c;s=conv(s,l)
    return [count,F(sum(i*v for i,v in enumerate(s)),sum(s)),sum(s[count:]),sum(s),F(sum(s[count:]),sum(s))]
def antipodes(ed,merge):
    detail=[];summary=[];prob=[]
    panels=series(ed)
    stats={}
    for pg,seq in panels.items():
        n=len(seq)
        if n<8 or n%2:continue
        chars=''.join(flat(s)[-1] for i,t,s,b in seq)
        if merge:chars=chars.replace('m','n')
        single=measure(chars),match_dist(chars)
        v=moments({pg:single})
        detail.append([ed,merge,pg,n,chars,int(pg!='f67v2'),*v])
        if pg!='f67v2':stats[pg]=single
        for i,k in enumerate(single[1]):prob.append([ed,merge,pg,i,k,sum(single[1]),F(k,sum(single[1]))])
    for omit in ['-']+list(stats):
        z={p:v for p,v in stats.items() if p!=omit}
        summary.append([ed,merge,omit,len(z),*moments(z)])
    return detail,summary,prob
def run():
    series_table()
    a=[];b=[];c=[];d=[];e=[]
    for ed in FILES:
        for comma,k in product([0,1],['o','o+qo','o+e']):
            f,g=side(ed,comma,k)
            a+=f;b+=g
            if not comma:print(ed,k,g[0][4:6],*[round(float(x),4) for x in g[0][6:]])
        for m in [1,0]:
            f,g,j=antipodes(ed,m)
            c+=f;d+=g;e+=j
            print(ed,m,g[0][4],float(g[0][5]),float(g[0][-1]))
    table('side','edition split prefix panel type n first last gap first_only last_only test',a)
    table('vote','edition split prefix omit n inward gap_i gap_o difference correct ties ge total p',b)
    table('ends','edition merged panel n sequence test matches mean ge total p',c)
    table('opposite','edition merged omit n matches mean ge total p',d)
    table('density','edition merged panel k assignments total mass',e)
if __name__=='__main__':run()
