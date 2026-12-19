from iv import B,read
import json,csv,random
import numpy as np
from paths import pairdata,maps
D=B/'direction'
def tables():
    M=maps(pairdata(read())['dot'])
    W={}
    for q,v in M.items():
        x=2**v
        z=v+np.log2(x.sum()/x.sum(axis=1)[:,None]/x.sum(axis=0)[None,:])
        W[q]={chr(97+i):{chr(97+j):round(float(w),10) for j,w in enumerate(row)} for i,row in enumerate(z)}
    return W
def prepare():
    W=tables()
    r=random.Random(2276)
    data=[a for a in read() if a.kind in ('P1','Pb','Pr','Pc','Ri') and len(a.words)>=6]
    r.shuffle(data)
    with (D/'key.tsv').open('w') as k,(D/'blind/sample.tsv').open('w') as s:
        print('id\tloc\tkind\tQ\torder',file=k)
        print('id\tcode\tbody',file=s)
        for i,v in enumerate(data):
            sign=r.choice([-1,1])
            print(i,v.name,v.kind,v.q,sign,sep='\t',file=k)
            print(i,v.q if v.q in W else '-',' '.join(w or '-' for w in v.words[::sign]),sep='\t',file=s)
    (D/'blind/weights.json').write_text(json.dumps(W,sort_keys=True))
if __name__=='__main__':prepare()
