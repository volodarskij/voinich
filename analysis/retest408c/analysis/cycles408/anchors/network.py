"""Shape only. No target is used to set the decision rule. CPU, deterministic."""
import sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from nnshape import torch,nn,F,np,read,write,normalize,readings,classifier
from collections import Counter
import time
SEEDS=(5711,5712,5713)
def learn(X,y,test,classes,seed,epochs=11):
    torch.manual_seed(seed)
    net=classifier()
    net[-1]=nn.Linear(36*5*5,classes)
    net.to(memory_format=torch.channels_last)
    opt=torch.optim.AdamW(net.parameters(),lr=.0025,weight_decay=.008)
    decay=torch.optim.lr_scheduler.CosineAnnealingLR(opt,epochs,eta_min=.00023)
    weights=len(y)/(classes*torch.bincount(y))
    for _ in range(epochs):
        net.train()
        for ix in torch.randperm(len(X)).split(256):
            v=net(readings(X[ix]).contiguous(memory_format=torch.channels_last))
            loss=(weights[y[ix]]*F.cross_entropy(v,y[ix],reduction='none')).mean()
            opt.zero_grad(set_to_none=True);loss.backward();opt.step()
        decay.step()
    net.eval()
    with torch.inference_mode():
        return torch.cat([net(t[:,:,4:-4,4:-4].contiguous(memory_format=torch.channels_last)) for t in test.split(256)]).numpy()
def ridge(A,y,E,classes):
    def flat(v):
        return F.avg_pool2d(v,2).squeeze(1)[:,2:12,2:12].reshape(len(v),-1).numpy().astype(float)
    X=flat(A);z=flat(E);y=y.numpy()
    w=1/(classes*np.bincount(y)[y])
    avg=w@X;X=X-avg
    coef=np.linalg.solve((X.T*w)@X+np.eye(X.shape[1])*.0001,X.T@(np.eye(classes)[y]*w[:,None]))
    return (z-avg)@coef
def experiment(classes):
    rows=read('anchors/tokens.tsv')
    z=np.load(H/'private.npz')
    meta=read('anchors/frames.tsv')
    ix=np.array([i for i,r in enumerate(rows) if r['label'] in classes])
    labels=np.array([classes.index(rows[i]['label']) for i in ix])
    held=np.array([rows[i]['hand']=='1' for i in ix])
    train=normalize(z['x'][ix[~held]])
    y=torch.tensor(labels[~held],dtype=torch.int64)
    E=normalize(np.concatenate([z['x'][ix[held]],z['t']]))
    n=int(held.sum());k=len(classes)
    outputs={'ridge':ridge(train,y,E,k)}
    for seed in SEEDS:
        start=time.monotonic()
        outputs[seed]=learn(train,y,E,k,seed)
        print(classes,seed,round(time.monotonic()-start,1),flush=True)
    outputs['mean']=np.mean([outputs[seed] for seed in SEEDS],axis=0)
    perf=[];scores=[];answers=[];decisions=[]
    for model,o in outputs.items():
        pred=o.argmax(1);actual=labels[held]
        conf=np.zeros((k,k),int)
        for a,b in zip(actual,pred[:n]):conf[a,b]+=1
        for a,w in enumerate(classes):
            perf.append([model,w,int((y==a).sum()),conf[a].sum(),conf[a,a],conf[a,a]/conf[a].sum(),*conf[a]])
        print(classes,model,(conf.diagonal()/conf.sum(1)).round(3),flush=True)
        for i,j in enumerate(ix[held]):
            decisions.append([model,j,classes[actual[i]],classes[pred[i]],*map(float,o[i])])
        for r,v in zip(meta,o[n:].reshape(len(meta),81,k)):
            call=np.argmax(v.mean(0));votes=v.argmax(1)
            scores.append([model,r['name'],r['symbol'],classes[call],classes[votes[0]],int(sum(votes==call)),*map(float,v.mean(0))])
            if model=='mean':
                for i,t in enumerate(v):answers.append([r['name'],i,classes[t.argmax()],*map(float,t)])
    base='anchors/net_'+classes
    cols=' '+' '.join(classes)
    write(base+'_controls.tsv','model reference n_train n_test right recall'+cols,perf)
    write(base+'_decisions.tsv','model index actual prediction'+cols,decisions)
    write(base+'_outputs.tsv','model name ZL prediction unperturbed votes'+cols,scores)
    write(base+'_placements.tsv','name j prediction'+cols,answers)
if __name__=='__main__':
    torch.set_num_threads(3)
    torch.use_deterministic_algorithms(True)
    for classes in ('km','kmfpt'):experiment(classes)
