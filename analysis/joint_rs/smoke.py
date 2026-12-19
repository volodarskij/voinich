"""Brute-force reference + artificial readings in the actual F84 pattern."""
import numpy as np
from manuscript import *
def brute(m):
    # Build every rule by direct evaluation on concatenated tokens, including
    # their held-out positions. Check all starts; no prefix index.
    rng=random.Random(874+m)
    sample=templates()
    qs={k:sample[k] for k in ('Z00000','Z00001','Z11111','IT')}
    bank={'r'+str(i):''.join(rng.choices(AZ[:m],k=n)) for i,n in enumerate([54,59,61,97,128])}
    bank['runs']='a'*98
    name='tiny'+str(m)
    with tempfile.TemporaryDirectory() as work:
        qp=Path(work)/'q';bp=Path(work)/'b'
        inputs(qp,qs)
        bp.write_text(''.join(f'{k} {v}\n' for k,v in bank.items()))
        res=subprocess.run([str(EXE),str(m),str(bp),str(qp),'1','0'],text=True,stdout=subprocess.PIPE,check=True)
    parsed=[row.split('\t') for row in res.stdout.splitlines()]
    stats={r[1]:r for r in parsed if r[0]=='S'}
    cases=[]
    for key,(ls,n) in qs.items():
        seen={};pairs=[]
        for i,w in enumerate(sum(ls,[])[:n+36]):
            if w and i!=seen.setdefault(w,i):pairs.append((seen[w],i))
        left,right=np.array(pairs).T
        train=right<n
        opts=[('plain',0,0)]
        opts.extend((rule,x,0) for rule in ['position','line','parity','oddline','occurrence','column'] for x in range(1,m))
        opts.extend((rule,x,y) for x in range(m) for y in range(m) for rule in ['period3','flip','carry','linepos'])
        rules={}
        for rule,a,b in opts:
            vals=np.array(shifts(ls,rule,a,b))
            d=(vals[right]-vals[left])%m
            rules.setdefault(tuple(d),(rule,a,b))
        shifts_table=np.array(list(rules))[:,train]
        assert int(stats[key][4])==len(rules)
        labels=list(rules.values())
        original=[tuple(row[2:9]) for row in parsed if row[0]=='H' and row[1]==key]
        truth=[];passed6=0
        for title,t in bank.items():
            for d in [1,-1]:
                src=np.array([AZ.index(c) for c in t])
                for i in range(len(src)-n+1):
                    a=src[i:i+n][::d]
                    signature=(a[right[train]]-a[left[train]])%m
                    dist=shifts_table!=signature
                    passed6+=int(np.min(dist[:,:6].sum(axis=1))==0)
                    costs=dist.sum(axis=1)
                    for j in np.flatnonzero(costs<=1):
                        truth.append(tuple(map(str,[title,i,d,*labels[j],costs[j]])))
        assert sorted(original)==sorted(truth),(key,len(original),len(truth))
        assert passed6==int(stats[key][6])
        cases.append((m,key,len(rules),passed6,len(truth)))
    return cases
def injected():
    rng=random.Random(84732)
    qs=templates()
    mat=[]
    targets=[('plain',0,0),('period3',3,6),('carry',10,7),('flip',2,5),('linepos',8,3),('column',3,0),('oddline',5,0),('occurrence',7,0)]
    for m in [22,23,26]:
        lib={};tests={};meta=[]
        for i,(r,a,b) in enumerate(targets):
            for num,case in enumerate(['Z00000','Z00001','IT','Z11111']):
                ls,n=qs[case]
                tests[case]=(ls,n)
                key={};text=[];d=rng.choice([1,-1])
                for w,z in zip(sum(ls,[])[:n+36],shifts(ls,r,a,b)):
                    v=key.setdefault(w,rng.randrange(m))
                    text.append(AZ[(v+z)%m])
                reps=[y for x,y,*_ in edges(ls,n) if y<n]
                error=-1 if not num else reps[[0,0,5,-1][num]]
                if error>=0:text[error]=AZ[(AZ.index(text[error])+1)%m]
                title='test'+str(len(lib))
                lib[title]=''.join(text)[::d]
                meta.append((case,title,d,r,a,b,int(error>=0),error+1))
        stem='planted'+str(m)
        search(tests,lib,stem,m,True)
        audit(tests,lib,stem,m)
        results=tsv(OUT/(stem+'_audit.tsv'))
        for case,title,d,r,a,b,bad,j in meta:
            hits=[x for x in results if x['case']==case and x['book']==title and int(x['dir'])==d and int(x['offset0'])==(36 if d<0 else 0) and x['passed']=='1' and int(x['errors'])==bad]
            assert hits and all(x['first_bad']==(str(j) if j else '') for x in hits)
            mat.append([m,case,title,d,r,a,b,bad,j,len(hits)])
    table('plants.tsv','m case book direction rule a b mismatch at recovered',mat)
    print(len(mat),'planted alignments recovered')
if __name__=='__main__':
    data=[row for m in [3,5,22,23,26] for row in brute(m)]
    table('brute.tsv','m case rules starts6 best1',data)
    print('Brute force OK',len(data))
    injected()
