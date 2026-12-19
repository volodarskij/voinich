"""Reconstruct predictions in the first feedback sample without running the sampler."""
from pathlib import Path
import math,sys,numpy as np
from collections import defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'neural'))
from model import encode,ABC,FOLDS,restore,EOS,BOS,GAP,torch
from corpus import pages,read_book,write
@torch.inference_mode()
def run(ed):
    p=pages(ed)[0]
    assert p['id']=='f1r'
    book=read_book(ed,'feedback',0)
    net=restore(ed,next(i for i,group in enumerate(FOLDS) if p['q'] in group))
    for line,words in zip(p['lines'],book[p['id']]):line['words']=words
    x=encode(p)
    raw=net(x[:,None,:-1])[0][:,0].softmax(-1).double().numpy()
    labels=list(ABC)+['$']
    observed=defaultdict(list)
    output=[]
    j=0
    for line in p['lines']:
        for k,w in enumerate(line['words']):
            if not w:
                assert x[j,0]==GAP
                j+=1
                continue
            for index,c in enumerate(w+'$'):
                last=w[index-1] if index else '^'
                ix=labels.index(c)
                assert x[j,-1].item()==ix
                prev=observed[last]
                seen=np.bincount([v for v,_ in prev],minlength=len(labels))
                expected=sum((v for _,v in prev),np.zeros(len(labels)))
                adjusted=raw[j]*(4+seen)/(4+expected)
                adjusted/=adjusted.sum()
                output.append(dict(id=line['id']+'.w'+str(k+1),word=w,index=index+1,last=last,draw=c,n=len(prev),
                   count=seen[ix],expected=round(expected[ix],6),before=round(raw[j,ix],6),after=round(adjusted[ix],6),
                   first_choice=labels[raw[j].argmax()],new_choice=labels[adjusted.argmax()]))
                prev.append((ix,raw[j]))
                j+=1
    assert j==len(x)
    write(D/(ed+'_f1r.tsv'),output)
if __name__=='__main__':
    for e in ['ZL','IT']:run(e)
