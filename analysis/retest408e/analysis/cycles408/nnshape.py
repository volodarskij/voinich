"""Small CNN on numerical ink samples. No position, word, or sequence features."""
from core import *
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
import sys,time
holds=(3,2)
bands=(1,4,6,7,15)
seeds=(31601,31602,31603,31604,31605)
def normalize(x):
    dark,bg=np.quantile(x[:,3:-3,3:-3],[.08,.86],axis=(1,2))
    img=((bg[:,None,None]-x)/np.maximum(4,bg-dark)[:,None,None]).clip(0,1)
    return torch.tensor(img,dtype=torch.float32).unsqueeze(1)
def linear(A,y,E):
    def flat(v):
        return F.avg_pool2d(v,2).squeeze(1)[:,2:13,2:12].reshape(len(v),-1).numpy().astype(float)
    X=flat(A);z=flat(E);y=y.numpy()
    w=np.where(y>0,.5/(y>0).sum(),.5/(y<0).sum())
    avg=w@X;Z=X-avg
    coef=np.linalg.solve((Z.T*w)@Z+np.eye(Z.shape[1])*.0001,Z.T@(y*w))
    return (z-avg)@coef
def classifier():
    return nn.Sequential(nn.Conv2d(1,12,5,padding=2),nn.BatchNorm2d(12),nn.ReLU(),
       nn.AvgPool2d(2),nn.Conv2d(12,24,3,padding=1),nn.BatchNorm2d(24),nn.ReLU(),
       nn.AvgPool2d(2),nn.Conv2d(24,36,3,padding=1),nn.BatchNorm2d(36),nn.ReLU(),
       nn.Flatten(),nn.Dropout(.25),nn.Linear(36*5*5,1))
def readings(x):
    # Train over slightly different locations on the same ink traces.
    l=len(x)
    a=(torch.rand(l)*2-1)*.135
    k=1+(torch.rand(l)*2-1)*.1
    cs=torch.cos(a)*k;sn=torch.sin(a)*k
    u,v=(torch.rand(2,l)*2-1)*1.6
    m=torch.stack([cs,-sn,u/10,sn,cs,v/10],dim=1).reshape(l,2,3)*(20/28)
    grid=F.affine_grid(m,(l,1,20,20),align_corners=False)
    return F.grid_sample(x,grid,align_corners=False)
def learn(X,y,test,seed,epochs=9):
    torch.manual_seed(seed)
    net=classifier().to(memory_format=torch.channels_last)
    opt=torch.optim.AdamW(net.parameters(),lr=.0025,weight_decay=.008)
    decay=torch.optim.lr_scheduler.CosineAnnealingLR(opt,epochs,eta_min=.00023)
    weights=torch.where(y>0,.5/(y>0).float().mean(),.5/(y<0).float().mean())
    for epoch in range(epochs):
        net.train()
        for ix in torch.randperm(len(X)).split(256):
            v=net(readings(X[ix]).contiguous(memory_format=torch.channels_last)).flatten()
            loss=(weights[ix]*F.softplus(-v*y[ix])).mean()
            opt.zero_grad(set_to_none=True);loss.backward();opt.step()
        decay.step()
    net.eval()
    with torch.inference_mode():
        return torch.cat([net(t[:,:,4:-4,4:-4].contiguous(memory_format=torch.channels_last)).flatten() for t in test.split(256)]).numpy()
def report(y,s):
    yp=y>0;yn=y<0
    return (len(y),yp.sum(),(s[yp]>0).sum(),yn.sum(),(s[yn]<0).sum(),.5*((s[yp]>0).mean()+(s[yn]<0).mean()))
def experiment(probe=False):
    torch.set_num_threads(3)
    torch.use_deterministic_algorithms(True)
    rows=read('strokes.tsv')
    z=np.load(B/'strokes.npz')
    labels=np.array([1 if r['label']=='a' else -1 for r in rows])
    h=np.array([int(r['hand']) for r in rows])
    ok=np.array([r['used']=='1' and r['page'] not in ('f116v','f104r','f76r','f79v','f1r','f1v') for r in rows])
    before=np.array([r['next']=='r' for r in rows])
    start=before&np.array([r['previous']=='-' for r in rows])
    idx=np.array([int(r['index']) for r in read('sensor_points.tsv')])
    pix=z['x']
    tg=np.load(B/'plain_test.npz')['p']
    sensors=np.load(B/'sensor_values.npz')
    X=normalize(pix)
    results=[];pred=[];check=[];lens=[]
    t0=time.time()
    for hold in holds:
        mask=(h!=hold)&ok
        js=np.flatnonzero((h==hold)&ok)
        letters=read('end_centers.tsv')
        alltest=[('control',pix[js]),('first_photo',pix[idx])]+[('first_'+str(b),a) for b,a in zip(bands,sensors['first'])]
        testsets=[('last_photo',tg[:2].reshape(-1,28,28)),('other_photo',tg[2:].reshape(-1,28,28))]+[('last_'+str(b),a) for b,a in zip(bands,sensors['last'])]
        y=torch.tensor(labels[mask],dtype=torch.float32)
        T=normalize(np.concatenate([v for k,v in alltest+testsets]))
        answers={'ridge':linear(X[mask],y,T)}
        for seed in seeds:
            p=learn(X[mask],y,T,seed,1 if probe else 9)
            answers[str(seed)]=p
            print(hold,seed,'sec',round(time.time()-t0,1),flush=True)
            if probe:return
        answers['mean']=np.mean([answers[str(s)] for s in seeds],axis=0)
        for model,s in answers.items():
            pos=0
            for part,v in alltest:
                a=s[pos:pos+len(v)];pos+=len(v)
                ii=js if part=='control' else idx
                for cond,w in [('all',np.ones(len(ii),bool)),('before_r',before[ii]),('initial_r',start[ii])]:
                    results.append((hold,mask.sum(),model,part,cond,*report(labels[ii][w],a[w])))
                if model in ('mean','ridge'):
                    for j,val in zip(ii,a):check.append((hold,model,part,j,rows[j]['word'],rows[j]['label'],val))
            for part,v in testsets:
                a=s[pos:pos+len(v)];pos+=len(v)
                for j,q in enumerate(a.reshape(-1,81)):
                    k=j+(2 if part=='other_photo' else 0)
                    if int(letters[k]['hand'])!=hold:continue
                    pred.append((hold,model,part,k,letters[k]['word'],'a' if q[0]>0 else 'o',(q>0).sum(),(q<0).sum(),q[0],np.median(q),q.min(),q.max()))
                    lens.extend((hold,model,part,k,i,v) for i,v in enumerate(q))
            assert pos==len(s)
        write('cnn_scores.tsv','hold train model part check n a correct_a o correct_o BA',results)
        write('cnn_answers.tsv','hold model part j word center n_a n_o score median min max',pred)
        write('cnn_check.tsv','hold model part sample word true score',check)
        write('cnn_sensitivity.tsv','hold model part j sample score',lens)
if __name__=='__main__':experiment('--probe' in sys.argv)
