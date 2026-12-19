from pathlib import Path
import numpy as np
from collections import defaultdict
import re,csv,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
rng=np.random.default_rng(44)
def sequences(book,unit):
    runs=[]; prev=None
    for r in read(book):
        if r.kind not in ('P0','P1') or not all(r.words) or len(' '.join(r.words))<4:
            prev=None
            continue
        if prev!=r.p or r.start:runs.append([])
        runs[-1].append(r)
        prev=None if r.end else r.p
    for g in runs:
        f=int(re.search(r'\d+',g[0].p)[0])
        if unit=='lines':
            if len(g)>=4:yield f,g[0].name,''.join(r.words[0][0] for r in g)
        else:
            for r in g:
                if len(r.words)>=3:yield f,r.name,''.join(w[0] for w in r.words)
def table(name,cols):
    t=csv.writer((D/name).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
names='freq mask1 mask2 current current1 current2 return14'.split()
out=table('scores.tsv','unit book model N accuracy loss gain lo hi')
detail=table('forecast.tsv','unit book start index chars previous actual '+' '.join(names))
for unit in ('lines','words'):
    row=next(r for r in csv.DictReader(open(D.parent/'stage43/codes.tsv'),delimiter='\t') if r['unit']==unit and r['model']=='fit')
    code={k:int(v,2) for k,v in row.items() if len(k)==1}
    def cases(book,test):
        for f,loc,s in sequences(book,unit):
            if (f%3==0)!=test:continue
            x=list(map(code.get,s))
            for i in range(2,len(x)):
                a,b,c=x[i-2:i+1]
                m=a^b
                h=x[i-3]^a if i>=3 else -1
                yield f,loc,i+1,s[i-2:i+1],b^c,[(),(m,),(h,m),(b,),(b,m),(b,h,m)]
    counts=[defaultdict(lambda:np.zeros(32)) for _ in names]
    for *_,y,keys in cases('ZL',False):
        for d,k in zip(counts,keys):
            if -1 not in k:d[k][y]+=1
    for book in ('ZL','IT'):
        results=defaultdict(list)
        for f,loc,i,s,y,keys in cases(book,True):
            ps=[]
            for j,(d,k,parent) in enumerate(zip(counts,keys,[-1,0,1,0,3,4])):
                p=d[k]+(.5 if j==0 else 32*ps[parent])
                if j>=3:
                    valid=np.array([v^keys[3][0] for v in code.values()])
                    p[np.setdiff1d(np.arange(32),valid)]=0
                ps.append(p/p.sum())
            boost=ps[3].copy()
            boost[keys[1][0]]*=1.4
            ps.append(boost/boost.sum())
            p=np.array(ps)
            guess=p.argmax(1)
            assert (keys[1][0]==y)==(s[0]==s[2])
            detail.writerow([unit,book,loc,i,s,*[f'{v:05b}' for v in [keys[1][0],y,*guess]]])
            results[f].append(np.r_[-np.log2(p[:,y]),guess==y,y==keys[1][0],p[3,keys[1][0]],1])
        sums=np.array([np.sum(v,0) for v in results.values()])
        avg=sums.sum(0)/sums[:,-1].sum()
        idx=rng.integers(len(sums),size=(5000,len(sums)))
        bs=sums[idx].sum(1)
        bs/=bs[:,[-1]]
        print(unit,book,len(sums),int(sums[:,-1].sum()),'repeat vs current',avg[-3:-1],np.percentile(bs[:,-3]-bs[:,-2],[2.5,97.5]))
        for j,name in enumerate(names):
            ref=0 if j<3 else 3
            ci=np.percentile(bs[:,ref]-bs[:,j],[2.5,97.5])
            out.writerow([unit,book,name,int(sums[:,-1].sum()),avg[7+j],avg[j],avg[ref]-avg[j],*ci])
            print(name,*np.round([avg[7+j],avg[j],avg[ref]-avg[j],*ci],4))

        def gap(s):
            return sum(a==c for a,c in zip(s,s[2:]))/(len(s)-2)-sum(s.count(a)-1 for a in s)/(len(s)*(len(s)-1))
        sequences_cache=list(sequences(book,unit))
        diff=np.array([sum((len(s)-2)*gap(s) for ff,_,s in sequences_cache if ff==f) for f in results])
        assert sum(len(s)-2 for f,_,s in sequences_cache if f%3==0)==sums[:,-1].sum()
        print('excess vs shuffle',diff.sum()/sums[:,-1].sum(),np.percentile(diff[idx].sum(1)/sums[:,-1][idx].sum(1),[2.5,97.5]))
