"""Cross-bifolium, within-ring retrieval of seven vs eight points."""
from dataclasses import dataclass
from common import np, group, read, rows, write, sheet, OLD

@dataclass(frozen=True)
class Item:
    name:str
    ring:str
    pos:int
    txt:str
    rays:int

def sample(ed='ZL',mode='manual',both=False):
    a,b=({r.name:r for r in read(t) if r.kind=='Lz' and all(r.words)}
         for t in (ed,'IT' if ed=='ZL' else 'ZL'))
    rev={r['address']:int(r['review']) for r in rows(OLD/'stars_review.tsv')}
    auto={r['address']:int(r['automatic']) for r in rows(OLD/'ray_final.tsv')}
    data=[]
    for r in rows(OLD/'stars_scores.tsv'):
        n=r['address']
        if n not in a or r['assigned']!='1' or r['ring'] in ('f72v2.2','f72v3.2'):
            continue
        if both and (n not in b or ''.join(a[n].words)!=''.join(b[n].words)):continue
        y=rev.get(n,int(r['rays']))
        if mode=='auto':y=auto[n]
        if mode=='verified' and y!=auto[n]:continue
        if y in (7,8):
            data.append(Item(n,r['ring'],int(r['position']),''.join(a[n].words),y))
    order=group(data,lambda r:r.ring)
    active=[sorted(g,key=lambda r:r.pos) for g in order.values() if len({r.rays for r in g})==2]
    return len(data),[r for g in active for r in g]

def features(s):
    t='^'+s+'$'
    return {t[i:i+k] for k in (1,2,3) for i in range(len(t)-k+1)}

def kernel(words):
    vec=list(map(features,words))
    v={x:i for i,x in enumerate(sorted(set.union(*vec)))}
    X=np.zeros((len(vec),len(v)))
    for i,fs in enumerate(vec):
        X[i,[v[x] for x in fs]]=1/np.sqrt(len(fs))
    return X@X.T

class Game:
    def __init__(self,items):
        self.items=items
        self.rings=group(range(len(items)),lambda i:items[i].ring)
        self.words=[r.txt for r in items]
        self.sides=np.array([sheet(r.name) for r in items])
        self.allowed=(self.sides[:,None]!=self.sides[None,:])
        self.truth=np.array([r.rays==8 for r in items],dtype=np.int8)
        self.n8=np.zeros(len(items))
        self.n7=np.zeros(len(items))
        i0=[];i1=[];weights=[]
        for ids in self.rings.values():
            assert list(range(min(ids),max(ids)+1))==ids
            n=self.truth[ids].sum()
            self.n8[ids],self.n7[ids]=n,len(ids)-n
            for i in ids:
                for j in ids:
                    if i<j:
                        i0.append(i);i1.append(j)
                        weights.append(1/(n*(len(ids)-n)*len(self.rings)))
        self.u,self.v=np.array(i0),np.array(i1)
        self.factor=np.array(weights)
        assert np.all(self.n8*self.n7>0)

    def permutations(self,rng,count,ctl='rotate',truth=None):
        if truth is None:truth=self.truth
        y=np.broadcast_to(truth,(count+1,len(truth))).copy()
        for ids in self.rings.values():
            n=len(ids)
            if ctl=='rotate':
                shifts=rng.integers(0,n,size=(count,1))
                y[1:,ids]=truth[np.array(ids)[(np.arange(n)+shifts)%n]]
            elif ctl=='permute':
                y[1:,ids]=rng.permuted(y[1:,ids],axis=1)
            else:raise ValueError(ctl)
        return y

    def scores(self,labels,words=None):
        # Each row of labels is an entire reassignment. Cross-validation is
        # applied anew by a masked Gram matrix, with whole-sheet exclusion.
        K=kernel(self.words if words is None else words)*self.allowed
        parts=[]
        for lo in range(0,len(labels),1024):
            y=labels[lo:lo+1024]
            margins=(y/self.n8-(1-y)/self.n7)@K
            if lo==0: first=margins[0]
            advantage=(margins[:,self.u]-margins[:,self.v])*(y[:,self.u]-y[:,self.v])
            # Within a ring, same-class pairs have zero advantage. The signed
            # score is centred at 1/2 and divided by # opposite-class pairs.
            advantage[np.abs(advantage)<1e-10]=0
            parts.append(.5+.5*(np.sign(advantage)@self.factor))
        return np.concatenate(parts),first

def tail(auc):return (auc>=auc[0]-1e-10).mean()

def test(ed,mode,ctl,both,seed=1403,n=19999):
    count,data=sample(ed,mode,both)
    game=Game(data)
    outcome=game.permutations(np.random.default_rng(seed),n,ctl)
    auc,pred=game.scores(outcome)
    tag='_'.join([ed,mode,ctl]+(['shared'] if both else []))
    per,slots,choices=[],[],[]
    for name,ids in game.rings.items():
        w=[]
        for i in ids:
            a=data[i]
            slots.append([tag,name,a.name,sheet(a.name),a.pos,a.txt,a.rays,pred[i]])
            for j in ids:
                b=data[j]
                if a.rays==8 and b.rays==7:
                    diff=pred[i]-pred[j]
                    right=.5 if abs(diff)<1e-10 else int(diff>0)
                    choices.append([tag,name,a.name,b.name,a.txt,b.txt,diff,right])
                    w.append(right)
        per.append([tag,name,sheet(name),len(ids),int(game.n8[ids[0]]),len(w),w.count(1),w.count(0),w.count(.5),np.mean(w)])
    assert abs(np.mean([r[-1] for r in per])-auc[0])<1e-10
    return ([tag,count,len(slots),len(per),len(choices),sum(x[-1] for x in choices),
             auc[0],auc[1:].mean(),*np.quantile(auc[1:],[.025,.975]),len(auc),tail(auc)],per,slots,choices)

def calibration():
    _,data=sample()
    game=Game(data)
    rng=np.random.default_rng(411)
    recs=[]
    for trial in range(100):
        truth=game.permutations(rng,1)[1]
        coin=rng.integers(0,2,size=len(truth))
        cutoff=rng.random(len(truth))
        labels=game.permutations(rng,999,truth=truth)
        for rate in [1,.5,.25,0]:
            key=np.where(cutoff<rate,truth,coin)
            words=[('ok' if k else 'ot')+w for k,w in zip(key,game.words)]
            auc,_=game.scores(labels,words)
            recs.append([rate,trial,np.sum(key==truth),auc[0],tail(auc),int(tail(auc)<.05/3)])
    write('calibration.tsv','rate trial correct_prefix auc p pass',recs)
    write('power.tsv','rate trials mean_auc min_auc max_auc passed',
          ([rate,len(rs),np.mean([r[3] for r in rs]),min(r[3] for r in rs),
            max(r[3] for r in rs),sum(r[-1] for r in rs)] for rate,rs in group(recs,lambda r:r[0]).items()))

def main():
    report=[];units=[];words=[];pairs=[]
    for ed in ('ZL','IT'):
        for mode,ctl,agree in [('manual','rotate',False),('manual','permute',False),('auto','rotate',False),
                               ('verified','rotate',False),('manual','rotate',True)]:
            s,r,a,p=test(ed,mode,ctl,agree)
            report.append(s);units.extend(r);words.extend(a);pairs.extend(p)
    write('rays.tsv','test available used rings pairs correct_credit mean_auc null_mean q025 q975 draws p',report)
    write('rings.tsv','test ring sheet n eights pairs right wrong tie auc',units)
    write('slots.tsv','test ring address sheet position text rays score',words)
    write('comparisons.tsv','test ring eight seven text8 text7 advantage right',pairs)
    calibration()

if __name__=='__main__':main()
