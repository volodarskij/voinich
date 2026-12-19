"""Export the observed symbols and interval cut points. No reference messages are embedded."""
from pathlib import Path
import math,sys,json
import numpy as np
from stats import ROOT,texts,indexed
sys.path.insert(0,str(ROOT/'reader'))
from decode import restore,torch,encode,ABC,BOS,EOS
from corpus import pages

@torch.inference_mode()
def cuts(net,page):
    a=encode({'lang':page['lang'],'lines':[{'head':j%5==0,'end':j%5==4,'words':r} for j,r in enumerate(page['lines'])]})
    a=a[:640]
    raw=net(a[:,None,:-1])[0][:,0].softmax(-1).numpy()
    count=np.zeros((20,20))
    expected=np.zeros_like(count)
    assert len(ABC)==19
    lo=0;hi=1<<512
    data=[]
    for (prev,y),p in zip(a[:,[0,-1]].tolist(),raw):
        q=p*(4+count[prev])/(4+expected[prev])
        w=np.maximum(1,(32768*q/q.sum()+.5).astype(int))
        if prev==BOS:w[EOS]=0
        l=int(w[:y].sum());r=l+int(w[y]);s=int(w.sum())
        size=hi-lo
        hi=lo+size*r//s;lo+=size*l//s
        data.extend([l,r,s])
        count[prev,y]+=1
        expected[prev]+=p
        if hi-lo<1<<64:break
    assert hi-lo<1<<64
    return data

def main():
    net=restore('ZL',0).double().eval()
    meta=indexed('private/truth.tsv')
    pads=indexed('public/pads.tsv')
    obj=[{} for i in range(64)]
    for page in texts('public/challenge.jsonl'):
        id=page['id'];r=meta[id]
        obj[int(r['block'])][r['method']]=dict(id=id,lang=page['lang'],words=sum(page['lines'],[]),
            pad=pads[id]['pad'],cuts=cuts(net,page))
    fake=json.loads((ROOT/'fabricated.json').read_text())
    old=[w for p in pages('ZL') for line in p['lines'] for w in line['words'] if w][:280]
    data=json.dumps(dict(study=obj,original=old,keys=[r['mask'] for r in fake['examples']]),separators=(',',':'))
    path=ROOT.parents[1]/'Войнич_сообщения.html'
    path.write_text((ROOT/'viewer.template').read_text().replace('INSERT_DATA',data))
    print(path,path.stat().st_size)
if __name__=='__main__':main()
