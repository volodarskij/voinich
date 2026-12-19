from geometry import source,load_page
from iv import read
from paths import save,stacked
from collections import Counter
import numpy as np,math,re
def make():
    pages=source()
    for (q,page),rows in stacked([(r.q,r.p,r) for r in read()],[0,1]).items():
        if rows[0][2].lang not in ('A','B'):continue
        d=load_page(pages,page)
        words={w[0]:w for w in d['words']}
        def coords(r):
            if r.kind!='P0' or any(c.startswith('<') for c in r.cuts):return
            group=[words.get(f'{r.name}.w{i+1}') for i,w in enumerate(r.words)]
            if any(not x or not x[2] or (w and x[3]!=w) for x,w in zip(group,r.words)):return
            x=np.array([[g[2][0],g[2][2]] for g in group])
            if not (np.diff(x.mean(axis=1))>0).all():return
            return x
        coord=[coords(r) for q,page,r in rows]
        for i,(q,page,r) in enumerate(rows):
            if coord[i] is None:continue
            for step in (-1,1):
                j=i+step
                if j<0 or j>=len(rows) or coord[j] is None:continue
                cut=coord[j][-1,1]
                for where in ('center','begin'):
                    X=coord[i].mean(axis=1) if where=='center' else coord[i][:,0]
                    k=int(sum(X<=cut))
                    if k<2 or k>=len(X)-1:continue
                    a,b=r.words[k-1:k+1]
                    if not a or not b or r.cuts[k-1]!='.':continue
                    yield dict(Q=q,panel=page,locus=r.name,top=rows[j][2].name,step=step,where=where,start=int(r.start),index=k,
                               cut=int(cut),xL=float(X[k-1]),xR=float(X[k]),left=a,right=b)
def score(subset,tag,signs,where,step):
    count=Counter()
    byq=Counter()
    for r in subset:
        a,b=[int(bool(set(w)&set(signs))) for w in [r['left'],r['right']]]
        count[a,b]+=1
        byq[r['Q']]+=b-a
    n=len(subset)
    u,v,w=count[1,0],count[0,1],count[1,1]
    return dict(test=tag,signs=signs,where=where,step=step,n=n,left=u+w,right=v+w,both=w,
                diff=float((v-u)/max(n,1)),p=float(sum(math.comb(u+v,i) for i in range(v,u+v+1))/2**(u+v)),
                min_loo=v-u-max(byq.values(),default=0),nQ=len(byq),pos=sum(y>0 for y in byq.values()))
def main():
    data=list(make())
    save('edge_pairs.tsv',data)
    res=[]
    for mode in ('center','begin'):
        for step in (-1,1):
            g=[z for z in data if z['step']==step and z['where']==mode]
            for tag,sub in [('other',[v for v in g if v['Q']!='T']),('T',[v for v in g if v['Q']=='T']),('all',g),
                            ('start',[v for v in g if v['start']]),('body',[v for v in g if not v['start']])]:
                for signs in ('pf','kt','pfkt'):res.append(score(sub,tag,signs,mode,step))
    save('edge_summary.tsv',res)
if __name__=='__main__':main()
