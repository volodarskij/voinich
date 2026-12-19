"""Fresh estimators. No previous weights, teacher logits or labels enter fitting."""
import sys
import csv
import json
import math
import argparse
import random
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

ROOT=Path(__file__).resolve().parent
ABC='oeaydiklrtnqshcpfmg'
END=len(ABC)
SEEDS=(57,129)
EPOCHS=20
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)

def read(source):
    return [json.loads(row) for row in Path(source).read_text().splitlines() if row.strip()]

def write(file,rows):
    with file.open('w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def encode(page):
    n=[]
    for j,line in enumerate(page['lines']):
        for i,word in enumerate(line):
            top,bot=j%5==0,j%5==4
            f=[int(t) for t in (page['lang']=='A',page['lang']=='B',i==0,i==9,top,bot,i==0 and top,i==9 and bot)]
            s=[END]+[ABC.index(c) for c in word]+[END]
            n.extend([a,*f,b] for a,b in zip(s,s[1:]))
    return torch.tensor(n,dtype=torch.long)

class Residual(nn.Module):
    def __init__(self,width,d):
        super().__init__()
        self.d=d
        self.conv=nn.Conv1d(width,width,3,dilation=d)
        self.norm=nn.LayerNorm(width)
    def forward(self,x):
        z=self.norm(x).permute(1,2,0)
        return x+F.gelu(self.conv(F.pad(z,(2*self.d,0))).permute(2,0,1))

class Net(nn.Module):
    def __init__(self,family):
        super().__init__()
        self.embedding=nn.Embedding(END+2,24)
        self.kind=family
        if family=='lstm':
            self.memory=nn.LSTM(32,96)
            with torch.no_grad():
                self.memory.bias_hh_l0[96:192].zero_()
                self.memory.bias_ih_l0[96:192].copy_(torch.linspace(.5,4.,96))
        elif family=='conv':
            self.memory=nn.Sequential(nn.Linear(32,64),*[Residual(64,d) for d in (1,2,4,8,16)],nn.LayerNorm(64))
        else:
            raise ValueError(family)
        self.dropout=nn.Dropout(.12)
        self.readout=nn.Linear(96 if family=='lstm' else 64,END+1)
    def forward(self,x,state=None):
        f=torch.cat((self.embedding(x[...,0]),x[...,1:9].float()),dim=-1)
        if self.kind=='lstm':
            h,state=self.memory(f,state)
        else:
            h=self.memory(f)
        y=self.readout(self.dropout(h))
        y[...,END].masked_fill_(x[...,0]==END,-torch.inf)
        return y,state

def train(family,seed,folder):
    torch.manual_seed(seed)
    rng=random.Random(seed)
    pages=[encode(x) for x in read(ROOT/'public/train.jsonl')]
    assert len(pages)==96
    model=Net(family)
    opt=torch.optim.AdamW(model.parameters(),lr=.005 if family=='lstm' else .002)
    sch=torch.optim.lr_scheduler.CosineAnnealingLR(opt,EPOCHS-1,eta_min=.00025)
    history=[]
    # Within each batch all pages start with a clean state. Padding only occurs
    # after their last sign. CNN windows overlap by its full 62-symbol history.
    for epoch in range(EPOCHS):
        rng.shuffle(pages)
        loss_sum=0
        for start in range(0,len(pages),24):
            batch=nn.utils.rnn.pad_sequence(pages[start:start+24],padding_value=-1)
            target=batch[:,:,-1]
            x=batch[:,:,:9].clamp_min(0)
            state=None
            for k in range(0,len(x),128):
                begin=max(k-62,0) if family=='conv' else k
                opt.zero_grad(set_to_none=True)
                scores,state=model(x[begin:k+128],state)
                if state is not None:state=tuple(h.detach() for h in state)
                loss=F.cross_entropy(scores[k-begin:].flatten(0,1),target[k:k+128].flatten(),ignore_index=-1,reduction='sum')
                loss_sum+=loss.item()
                (loss/(24*128)).backward()
                nn.utils.clip_grad_norm_(model.parameters(),1.)
                opt.step()
        if epoch<EPOCHS-1:sch.step()
        bpc=loss_sum/(math.log(2)*sum(map(len,pages)))
        history.append(dict(epoch=epoch+1,train=bpc))
        if epoch in (0,4,9,14,19):print(family,seed,epoch+1,bpc,flush=True)
    folder.mkdir(exist_ok=True,parents=True)
    write(folder/f'{family}_{seed}.tsv',history)
    torch.save(model.state_dict(),folder/f'{family}_{seed}.pt')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('family',choices=['lstm','conv'])
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('--out',type=Path,default=ROOT/'fit')
    a=p.parse_args()
    train(a.family,a.seed,a.out)
