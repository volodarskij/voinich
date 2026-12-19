"""Same number of observed transitions for each of the two previous paragraphs."""
from contexts import *
from predict import EYE

def detail(ed,p,c,y,pr,labels):
    ans=[]
    for j in range(3,max(labels,default=0)+1):
        ids=[np.flatnonzero(labels==k) for k in (j-2,j-1,j)]
        target=ids[-1]
        m=min(len(k) for k in ids[:2])
        if m==0 or len(target)==0:continue
        obs,exp=history(c[target],y[target],pr[target])
        def bits(state):
            q=distribution(quantize(adjust(pr[target],state),c[target]))
            return loss(q,y[target])
        record=dict(ed=ed,quire=p['q'],id=p['id'],para=j,steps=m,
                    words=int((y[target]==EOS).sum()),base=bits((obs,exp)))
        for tag,w in zip(('far','near'),ids[:2]):
            selected=w[-m:]
            assert selected.max()<target.min()
            one=np.zeros((EOS+1,EOS+1))
            two=np.zeros_like(one)
            np.add.at(one,c[selected],EYE[y[selected]])
            np.add.at(two,c[selected],pr[selected])
            record[tag]=bits((obs+one[c[target]],exp+two[c[target]]))
        ans.append(record)
    return ans

@torch.inference_mode()
def measure_pairs(ed,ps):
    result=[]
    for fold,qs in enumerate(FOLDS if ed!='sim' else ['T']):
        net=restore('ZL' if ed=='sim' else ed,fold).double().eval()
        for p in ps:
            if p['q'] not in qs:continue
            data=encode(p)
            allq=net(data[:,None,:-1])[0][:,0].softmax(-1).numpy()
            use=data[:,0].numpy()!=GAP
            c=data[:,0].numpy()[use]
            y=data[:,-1].numpy()[use]
            par=[];block=0
            for j,i,word,f in locations(p):
                if i==0 and f[4]:block+=1
                if word:par.extend([block]*(len(word)+1))
            assert len(par)==len(y)
            result.extend(detail(ed,p,c,y,allq[use],np.asarray(par)))
    return result

def reduce(rows):
    rng=np.random.default_rng(35840)
    out=[]
    for ed in sorted(set(r['ed'] for r in rows)):
        for mode in (['all'] if ed=='sim' else ['all','noT','T']):
            parts=[r for r in rows if r['ed']==ed and (mode=='all' or (r['quire']=='T')==(mode=='T'))]
            by=defaultdict(lambda:np.zeros(4))
            for r in parts:
                by[r['id']]+=[r[k] for k in ('words','base','far','near')]
            x=np.stack(list(by.values()))
            total,base,far,near=x.sum(0)
            n=len(by)
            b=x[rng.integers(0,n,(10000,n))].sum(1)
            lo,hi=np.percentile((b[:,2]-b[:,3])/b[:,0],[2.5,97.5])
            out.append(dict(ed=ed,subset=mode,pages=n,targets=len(parts),words=int(total),
                       gain_far=(base-far)/total,gain_near=(base-near)/total,
                       near_minus_far_gain=(far-near)/total,lo=lo,hi=hi,near_wins=int((x[:,3]<x[:,2]).sum())))
    return out

if __name__=='__main__':
    if '--sim' in sys.argv:
        ps=[dict(p,q='T',lines=[dict(words=r,head=j%5==0,end=j%5==4) for j,r in enumerate(p['lines'])])
            for p in read(ROOT/'out/empty.jsonl')]
        assert len(ps)==40
        rows=measure_pairs('sim',ps)
        name='synthetic'
    else:
        rows=sum([measure_pairs(ed,pages(ed)) for ed in ['ZL','IT']],[])
        name='manuscript'
    write(ROOT/f'out/{name}_pairs.tsv',rows)
    s=reduce(rows)
    write(ROOT/f'out/{name}_distance.tsv',s)
    for r in s:print(r)
