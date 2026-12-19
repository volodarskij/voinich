"""Where do the last three signs come from? Alternative word spacings and line pairings."""
from search import *
from dataclasses import replace
BIB='sanctus'*3+'dominusdeusomnipotensquieratetquiestetquiuenturusest'
MASS='sanctus'*3+'dominusdeussabaothplenisuntcaelietterragloriatua'
def window(q,t):
    return prior.compatible(q.split('|')[0],t)
def slice_pair(above,below,allgroups=False):
    if allgroups and len(below)>len(above):
        above=above+['!']*(len(below)-len(above))
    return ''.join(prior.cut(a,b) if a and b else '|' for a,b in zip(above,below))[::-1]
def variants():
    base=pages('ZL')['f108r']
    variants=[];traces=[]
    for a,b,c in itertools.product((0,1),repeat=3):
        data=[(r,l.copy()) for r,l in base];cname=f'{a}{b}{c}'
        for r,l in data:
            if r.line==46 and a:assert l[1:3]==['qokeed','y'];l[1:3]=['qokeedy']
            if r.line==47 and b:assert l[8:10]==['ched','al'];l[8:10]=['chedal']
            if r.line==48 and c:assert l[1:3]==['qokeo','l'];l[1:3]=['qokeol']
        if cname=='101':
            for (r,ls),(v,ws) in zip(data,pages('IT')['f108r']):
                if 46<=r.line<=49:assert ls==ws
        clean={r.line:l for r,l in data}
        for mode,trim in (('paired','suffix'),('paired','both'),('all','suffix'),('direct','suffix')):
            result=next((s[k:],loc[k:]) for p,s,loc in lines(data={'f108r':data},method=mode,trim=trim) if 'f108r.49:5.4' in loc for k in (loc.index('f108r.49:5.4'),))
            q,loc=result
            m=window(q,BIB)
            projected=prior.read(q)
            variants.append([cname,mode,trim,m,loc[m],q[:50],projected[:50],BIB[m],projected[m],sum(t==v for t,v in zip(MASS[:34],projected))])
            if mode=='paired' and trim=='suffix':
                for j,(ch,location) in enumerate(zip(q[:64],loc)):
                    traces.append([cname,j+1,location,ch,projected[j],BIB[j:j+1],MASS[j:j+1]])
        for keep in (False,True):
            t=slice_pair(clean[46],clean[47],keep)
            prefix=('ot'+''.join(clean[49][1:4])+clean[49][4][:4])[::-1]
            assert window(prefix,BIB)==len(prefix)==26
            q=prefix+t
            m=window(q,BIB)
            variants.append([cname,'keep_excess' if keep else 'paired4','suffix',m,'',q[:50],prior.read(q[:50]),BIB[m],prior.read(q[m:m+1]),sum(t==v for t,v in zip(MASS[:34],prior.read(q)))])
    tsv(B/'spacings.tsv','merges channel trim correct first_error input output wanted got mass34',variants)
    tsv(B/'trace.tsv','merges index location eva found apocalypse mass',traces)
def alternatives():
    output=[];witness=[];twins=[]
    for v in ('IT','ZL','ZL+'):
        pgs=pages(v)
        groups=[(row.q,row.name,words) for p,r in pgs.items() for row,words in r if row.q=='T']
        blocks=[(p,a.name,b.name,u,z) for p,ls in pgs.items() for i,((a,u),(b,z)) in enumerate(zip(ls,ls[1:]),1) if i%2==0 and a.q=='T']
        for collection in ('observed','all','frozen47','frozen46'):
            sample=((a,b,x,y) for p,a,b,x,y in blocks) if collection=='observed' else ((a,b,x,y) for _,a,x in groups if collection!='frozen46' or a=='f108r.46' for _,b,y in groups if a!=b and (collection!='frozen47' or b=='f108r.47'))
            counts=Counter()
            for a,b,u,z in sample:
                t=slice_pair(u,z)
                n=window(t,BIB[26:])
                counts[n]+=1
                if n>=4 or (n>=3 and collection!='all'):
                    witness.append((v,collection,a,b,n,t[:18],prior.read(t[:18])))
            output.append((v,collection,sum(counts.values()),*[sum(x for k,x in counts.items() if k>=j) for j in (1,2,3,4,6)],max(counts)))
        for p,r in pgs.items():
            w=[(a.name,j+1,text) for a,l in r for j,text in enumerate(l)]
            for j in range(len(w)-1):
                if w[j][2]==w[j+1][2]=='qokeedy':
                    prev=w[j-1][2] if j else ''
                    nex=w[j+2][2] if j+2<len(w) else ''
                    twins.append([v,p,w[j][0],w[j][1],prev,nex,int(prev.endswith('edy') and nex.startswith('qoke')),int(prev=='lchedy' and nex.startswith('qoke'))])
    tsv(B/'combinations.tsv','edition upper_lower pairs at1 at2 at3 at4 at6 best',output)
    tsv(B/'witness.tsv','edition group above below n input read',witness)
    tsv(B/'twins.tsv','edition side line ordinal previous next triple prefix24',twins)
if __name__=='__main__':variants();alternatives()
