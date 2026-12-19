"""Encrypt real matrices harvested from Latin outside the template library."""
import os,subprocess
from prepare import *
from evaluate import write
sys.path.insert(0,str(B.parent/'density'))
from source import books

def cross(folder):
    val=Counter();ref=Counter()
    for g,title,w in books():
        if g=='Latin':ref.update(w)
        if g=='Vulgate':val.update(w)
        if g=='Italian':break
    print('independent source totals',len(val),val.total(),'bank',len(ref),ref.total(),flush=True)
    lib=np.loadtxt(folder/'library',dtype=int).reshape(-1,14,5)
    labels=[s.split() for s in (folder/'names').read_text().splitlines()]
    names={tuple(sorted(s[:14])+sorted(s[14:])) for s in labels}
    cols={tuple(sorted(s[14:])) for s in labels}
    rng=np.random.default_rng(85562)
    problems=[]
    with (folder/'other').open('w') as stream:
        for i,(p,s,v) in enumerate(combos(val)):
            a=[p[j] for j in rng.permutation(14)]
            b=[s[j] for j in rng.permutation(5)]
            answers=np.array([[r+c for c in b] for r in a])
            t=np.array([[val[r+c] for c in b] for r in a])
            key=np.array([[ref[r+c] for c in b] for r in a])
            assert sorted(t.ravel())==sorted(v)
            save(stream,'other'+str(i),t)
            problems.append((answers,t,key,int(tuple(sorted(p)+sorted(s)) in names),int(tuple(sorted(s)) in cols),a,b))
    with (folder/'otherfit').open('w') as stream:
        subprocess.run([folder/'solve',folder/'library',folder/'other'],env={**os.environ,'OMP_NUM_THREADS':os.environ.get('OMP_NUM_THREADS','3')},stdout=stream,check=True)
    data=defaultdict(list);guess=defaultdict(dict)
    for line in (folder/'otherfit').read_text().splitlines():
        case,h,id,other,loss,*maps=line.split()
        i,h,id=int(case[5:]),int(h),int(id)
        r=list(map(int,maps[:14]));s=list(map(int,maps[14:]))
        actual,t,true,_,_,_,_=problems[i]
        pred=np.array([[labels[id][a]+labels[id][b+14] for b in s] for a in r])
        ct=lib[id][r,:][:,s]
        ix=(h,slice(None)) if h<14 else (slice(None),h-14)
        axis=int(h>=14)
        if axis not in guess[i]:guess[i][axis]=np.full((14,5),'',dtype=object)
        guess[i][axis][ix]=pred[ix]
        vis=t.copy();vis[ix]=0
        base=vis.sum(axis=axis)/vis.sum()
        def gain(v):
            return float(t[ix]@np.log2(v/v.sum()/base))
        data[i,axis].append([int((pred[ix]==actual[ix]).sum()),gain(ct[ix]),gain(true[ix]+.5)])
    result=[]
    for i,(_,t,true,found,known,p,s) in enumerate(problems):
        item=[i,int(t.sum()),int((true>0).sum()),found,known,int((guess[i][0]==guess[i][1]).sum())]
        for j in range(2):
            assert len(data[i,j])==(5 if j else 14)
            hit,model,correct=np.sum(data[i,j],axis=0)
            item.extend([int(hit),round(float(model/t.sum()),7),round(float(correct/t.sum()),7)])
        result.append([*item,','.join(p),','.join(s)])
    write('other.tsv','id n in_bank same_template same_ends agreement row_words row_bits row_supplied_key col_words col_bits col_supplied_key starts endings',result)
    z=np.array([v[:12] for v in result],dtype=float)
    print('external Latin tables',len(result),'true templates',int(z[:,3].sum()),'known suffix sets',int(z[:,4].sum()))
    for i in [2,5,6,7,8,9,10,11]:
        print(i,'sum',round(float(z[:,i].sum()),6),'median',round(float(np.median(z[:,i])),6),'positive',int((z[:,i]>0).sum()))
    print('both gains positive, fitted',int(((z[:,7]>0)&(z[:,10]>0)).sum()),'supplied',int(((z[:,8]>0)&(z[:,11]>0)).sum()))
if __name__=='__main__':cross(Path(sys.argv[1]))
