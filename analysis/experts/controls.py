"""Role probes of initialized networks and frozen random readouts of trained dense models."""
from network import *
from probe import run as probe
from make_data import write

@torch.no_grad()
def bank(ed,part,sample=None):
    if sample is None:
        g=read(D/f"data/{ed}_{part}.tsv")
        lens=np.array([len(row["text"]) for row in g])
        length=lens.sum()
        start=np.r_[0,lens.cumsum()[:-1]]
        right=np.delete(np.arange(length),start)
    else:length=sample.length
    results={'untrained':[],'dense_projection':[]}
    for direction in ['fwd','rev']:
        graph=dataset(ed,part,direction)
        offsets=np.r_[0,graph.lengths.cumsum()]
        for seed in SEEDS:
            torch.manual_seed(seed)
            ref=Predictor('moe').eval()
            base,_=restore(ed,direction,'dense',seed)
            for name,body in [('untrained',ref.body),('dense_projection',base.body)]:
                raw=np.empty((length,4))
                for ix,n,x,_ in graph.batches(batch=48):
                    gate=ref.router(body(x)).softmax(-1).numpy()
                    for i,j in enumerate(ix):
                        v=gate[i,:n[i]]
                        raw[offsets[j]:offsets[j+1]]=v if direction=='fwd' else v[::-1]
                indices=sample.indices if sample is not None else (right if direction=="fwd" else right-1)
                results[name].append(probe.features(raw[indices]))
    return {k:np.column_stack(v) for k,v in results.items()}

def compare(ed):
    train=probe.sample(ed+'_train');test=probe.sample(ed+'_test')
    a=bank(ed,'train',train);b=bank(ed,'test',test)
    a['trained']=probe.gates(ed+'_train',train)
    b['trained']=probe.gates(ed+'_test',test)
    y=test.y
    grid=probe.contexts(np.vstack([train.window,test.window]))
    _,interval=probe.bootstrap(test.folio)
    results=[];prices={}
    for model in ['trained','untrained','dense_projection']:
        xx=np.vstack([a[model],b[model]])
        sets=probe.crossfit(grid,xx,train.y,train.folio)
        for k in [0,3]:
            _,fitted,steps,grad=probe.predict(sets[k,k],np.arange(xx.shape[1]),train.y)
            loss=-fitted[np.arange(len(y)),y]/math.log(2)
            prices[model,k]=loss
            diff=loss-prices['trained',k]
            lo,hi=interval(diff)
            acc,f1,_=probe.scores(y,fitted)
            results.append(dict(ed=ed,method=model,k=k,n=len(loss),bits=loss.mean(),accuracy=acc,macroF1=f1,
                           gain_trained=diff.mean(),lo=lo,hi=hi,steps=steps,grad_inf=grad))
        del sets
    return results

if __name__=='__main__':write(D/'out/control.tsv',compare('ZL')+compare('IT'))
