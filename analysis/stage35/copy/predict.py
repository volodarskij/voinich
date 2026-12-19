"""Descriptive pre-specified imputation scores, units bits per six-form slot."""
from confirm import *

def metadata(rows):
    slots={}
    for i,r in enumerate(rows):
        for j,w in enumerate(r.words):
            if parse(w)[1]>=0:slots[len(slots)]=(r,j,bool(i and crosses(rows[i-1],r) and not r.end and rows[i-1].words[-1].endswith('m')))
    return slots

def scores():
    train=data()
    test=data(False)
    assert not (set(r.p for r in train)&set(r.p for r in test))
    pilot=network(train)[0]
    obs,bifs,edges,h,h2,l,prev=network(test,True)
    htrain=metadata(train);htest=metadata(test)
    prior=defaultdict(lambda:np.zeros(len(S)))
    page=defaultdict(lambda:np.zeros(len(S)))
    hand=defaultdict(lambda:np.zeros(len(S)))
    for i,(p,k,f,s) in enumerate(pilot):
        if f=='d':
            prior[k][s]+=1
            hand[htrain[i][0].hand,k][s]+=1
    for i,(p,k,f,s) in enumerate(obs):
        if f=='d':page[p,k][s]+=1
    source={(t,b):obs[a][3] for t,a,b in edges if t in ('L2','X') and obs[a][2]!=obs[b][2]}
    records=[]
    for i,(p,k,f,s) in enumerate(obs):
        if f!='d':continue
        row,j,m=htest[i]
        globalprior=(prior[k]+.5)/(prior[k].sum()+.5*len(S))
        handprior=hand[row.hand,k]+10*globalprior
        base=page[p,k]+5*handprior/handprior.sum()
        base[s]-=1
        base/=base.sum()
        assert base.min()>0
        left=np.ones(len(S));right=left.copy();lag2=left.copy();up=left.copy();last=left.copy()
        if l[i]=='n':left[2]=.5
        if h[i]=='a':right[[1,5]]=4.
        if ('L2',i) in source:lag2[source['L2',i]]=1.5
        if ('X',i) in source:up[source['X',i]]=1.5
        if m and k=='end':last[0]=2.
        rec=dict(name=row.name,idx=j+1,word=row.words[j],role=k,bifolio=bifs[i],hand=row.hand,
                 left=l[i],right=h[i],loss=-np.log2(base[s]))
        for tag,w in [('left_n',left),('right_a',right),('contacts',left*right),('lag2',lag2),('up',up),('last_m',last)]:
            rec[tag]=np.log2(w[s]/(base@w)) if w.max()!=w.min() else 0.
        records.append(rec)
    return records

def summarize_scores(records):
    out=[]
    for group in ('all','end'):
        subset=[z for z in records if group=='all' or z['role']==group]
        bifs=np.array([z['bifolio'] for z in subset])
        keys=np.unique(bifs)
        B=np.random.default_rng(3502).multinomial(len(keys),np.ones(len(keys))/len(keys),20000)
        n=B@np.array([np.sum(bifs==b) for b in keys])
        for method in ('loss','left_n','right_a','contacts','lag2','up','last_m'):
            bits=np.array([z[method] for z in subset])
            totals=np.array([bits[bifs==b].sum() for b in keys])
            boot=(B@totals)/n
            out.append(dict(set=group,method=method,N=len(subset),used=int((bits!=0).sum()),mean=bits.mean(),
                            lower=np.quantile(boot,.025),upper=np.quantile(boot,.975),total=bits.sum()))
    return out

if __name__=='__main__':
    records=scores()
    write('predictions.tsv',records)
    write('scores.tsv',summarize_scores(records))
