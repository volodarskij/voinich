"""Move reset points without changing text, line breaks, target locations or paragraph lengths."""
from collections import defaultdict,Counter
from inputs import np,D,load,NAMES,read
from models import Reader,torch,tensors
from train import groups,batches,SEEDS
from evaluate import read_probs,check,write,loss
from order import history_id,LAGS,REPEATS

def shifts(ed,a):
    lines=defaultdict(list)
    for r in read(ed):
        if r.kind=='P0':lines[r.p].append(r)
    by_page=defaultdict(list)
    for j,key in enumerate(a['id']):by_page[a['page_id'][j]].append(j)
    parts=[]
    moves=np.zeros(len(a['y']),int)
    for page,ix in by_page.items():
        page_lines=lines[page]
        starts=[0]+[k for k in range(1,len(page_lines)) if page_lines[k].start or page_lines[k-1].end]+[len(page_lines)]
        lengths=np.diff(starts)
        loc={r.name:j for j,r in enumerate(page_lines)}
        for i in range(1,len(lengths)):
            widths=np.roll(lengths,i)
            if np.array_equal(widths,lengths):continue
            groups_here=np.repeat(np.arange(len(widths)),widths)
            unit=np.array([groups_here[loc[a['id'][k].rsplit('.',1)[0]]]+100000*a['task'][k] for k in ix])
            for seq in np.split(np.array(ix),np.flatnonzero(np.diff(unit))+1):
                assert seq[-1]-seq[0]==len(seq)-1
                parts.append(seq)
                moves[seq]+=1
    return parts,moves

@torch.inference_mode()
def run(ed):
    a=load(ed)
    d=tensors(a)
    y=a['y']
    q=a['q']
    p=read_probs(ed)['ensemble']
    parts,moves=shifts(ed,a)
    print(ed,'false reset positions',moves.sum(),max(moves),flush=True)
    phony=np.zeros(len(y))
    for f in range(4):
        nets=[]
        for m in ['rnn','lstm','mamba']:
            for seed in SEEDS:
                net=Reader(m,d)
                net.load_state_dict(torch.load(D/ed/'weights'/f'{m}_{seed}_{f}.pt',map_location='cpu',weights_only=True))
                nets.append(net.eval())
        for idx,good in batches([v for v in parts if a['fold'][v[0]]==f]):
            prob=sum(net(d,idx,good).softmax(-1).double() for net in nets)/len(nets)
            ii=idx[good].numpy()
            np.add.at(phony,ii,loss(y[ii],prob.numpy()))
    phony=phony/np.maximum(1,moves)
    true=loss(y,p[1])
    whole=loss(y,p[2])
    recs=[]
    eligible=moves>0
    history=history_id(a)
    earlier=sum(np.load(D/ed/('order_'+m+'.npz'))['p'].astype(float) for m in ['rnn','lstm','mamba'])/3
    lag=-np.log2(earlier)
    long=[]
    details=[]
    for t,name in enumerate(NAMES):
        keep=eligible&(a['task']==t)
        for label,lst in [('rotated',phony),('page',whole)]:
            v=lst-true
            recs.append(dict(task=name,comparison=label,pages=len(np.unique(a['page'][keep])),actual=round(true[keep].mean(),7),other=round(lst[keep].mean(),7),**check(v[keep],q[keep])))
        for i in np.flatnonzero(keep):
            details.append(dict(id=a['id'][i],task=name,rotations=moves[i],actual=round(true[i],6),rotated=round(phony[i],6),page=round(whole[i],6)))
        for cutoff in [16,64]:
            k=(history>=cutoff)&(a['task']==t)
            for tag,w in list(zip(LAGS,lag))+[('mixed',lag[len(LAGS):len(LAGS)+REPEATS].mean(0)),('keep3',lag[-REPEATS:].mean(0))]:
                delta=w-lag[len(LAGS)-1]
                long.append(dict(task=name,cutoff=cutoff,lag=tag,bits=round(w[k].mean(),7),**check(delta[k],q[k])))
    write(D/ed/'edges.tsv',recs)
    write(D/ed/'edges_by_position.tsv',details)
    write(D/ed/'long.tsv',long)
if __name__=='__main__':
    import sys
    run(sys.argv[1])
