"""Cross-start ending prediction without using any plaintext."""
import sys,re
from pathlib import Path
from itertools import combinations
from collections import defaultdict, Counter
import csv
import numpy as np
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B.parent/'match'))
from prepare import open_data,check,LEX,json
starts,ends,ms=open_data()
train=ms['open56']
assert ends==['ey','edy','eey','eedy','y']
gen=np.random.default_rng(62584)
def folio(x):return re.match(r'f[0-9]+',x)[0]
skip={folio(addr) for group in json.loads((LEX / check.P).read_text()) for par in group for addr in par}
def observations(src):
    rows=[]
    for line in check.c.iv.read(src):
        f=folio(line.p)
        if f in skip or not line.kind.startswith('P'): continue
        for j,w in enumerate(line.words):
            m=re.fullmatch(r'(.+[kth]|[kth])(eedy|edy|eey|ey|y)',w)
            if not m:continue
            p,s=m.groups()
            rows.append((f,line.name,j+1,p,ends.index(s)))
    labels=starts+sorted({r[3] for r in rows}-set(starts))
    pages=sorted({r[0] for r in rows})
    x=np.zeros((len(pages),len(labels),5),dtype=int)
    for f,_,_,p,i in rows:
        x[pages.index(f),labels.index(p),i]+=1
    assert np.array_equal(x[:,:14].sum(axis=0),ms[src])
    return labels,pages,x,rows
def norm(x):return x/x.sum(axis=-1,keepdims=True)
def convert(x,task):
    if task=='five':return x
    a=x[...,:4].reshape((*x.shape[:-1],2,2))
    return a.sum(axis=-1 if task=='ee' else -2)
def rowpred(cat,target,t):
    # For all known starts remove the entire row, including its totals.
    group=(target[:,None]==cat[None,:]).astype(float)
    base=np.ones_like(group)
    np.fill_diagonal(group,0)
    np.fill_diagonal(base,0)
    return norm(group@t+.5),norm(base@t+.5)
def colpred(t,kind):
    # arrays in start-by-ending order. each target only uses the other columns.
    x=t[:,:4]+.5
    k=np.arange(4)
    if kind=='cross':pred=x[:,k^1]*x[:,k^2]/x[:,k^3]
    if kind=='e':pred=x[:,k^1]
    if kind=='d':pred=x[:,k^2]
    base=(x[:,k^1]+x[:,k^2]+x[:,k^3])
    return norm(pred.T),norm(base.T)
def gains(x,u,b):
    v=x.sum(axis=0)
    def hits(z):
        return int(v[np.arange(len(v)),z.argmax(axis=1)].sum())
    d=x*np.log2(u/b)
    perpage=d.sum(axis=(1,2))
    n=x.sum(axis=(1,2))
    raw=perpage.sum()/n.sum()
    pertype=np.divide(d.sum(axis=(0,2)),v.sum(axis=1),where=v.sum(axis=1)>0,out=np.zeros(len(v)))
    macro=pertype[v.sum(axis=1)>0].mean()
    ci=['-','-']
    if len(n)>1:
        indices=gen.integers(len(n),size=(4999,len(n)))
        numer=perpage[indices].sum(axis=1)
        den=n[indices].sum(axis=1)
        ci=list(np.round(np.quantile(numer[den>0]/den[den>0],[.025,.975]),6))
    return [int(n.sum()),int((v.sum(axis=1)>0).sum()),hits(u),hits(b),round(raw,6),*ci,round(macro,6)]
def shuffle(t):
    # All choices of two t-final and four k-final labels. Others are h-final.
    parts=[]
    for pair in combinations(range(len(t)),2):
        for four in combinations(sorted(set(range(len(t)))-set(pair)),4):
            a=np.full(len(t),'h');a[list(pair)]='t';a[list(four)]='k'
            parts.append(a)
    label=np.array(parts)
    assert Counter(p[-1] for p in starts)==Counter({'k':4,'t':2,'h':8})
    group=label[:,:,None]==label[:,None,:]
    group[:,np.arange(len(t)),np.arange(len(t))]=False
    return norm(group.astype(float)@t+.5)

def tsv(name,header,rows):
    with (B/name).open('w',encoding='utf-8',newline='') as f:
        csv.writer(f,delimiter='\t',lineterminator='\n').writerows([header.split(),*rows])
def main():
    report=[];folds=[];new=[];forecasts=[]
    source={src:observations(src) for src in ['ZL','IT']}
    input_data={'open56':(starts,[],train[None,:,:],[]),**source}
    cat=np.array([p[-1] for p in starts])
    for task in ['five','ee','d']:
        t=convert(train,task)
        shifted=shuffle(t)
        for src,(names,pages,cnt,rows) in input_data.items():
            total=convert(cnt,task)
            u,b=rowpred(cat,np.array([p[-1] for p in names]),t)
            data=total[:,:14]
            result=gains(data,u[:14],b[:14])
            w=data.sum(axis=0)
            null=(np.log2(shifted/b[:14])*w).sum(axis=(1,2))
            obs=(np.log2(u[:14]/b[:14])*w).sum()
            report.append([src,'14',task,*result,int((null>=obs-1e-8).sum()),len(null)])
            if task=='five':
                for i,p in enumerate(starts):
                    folds.append([src,p,ends[u[i].argmax()],ends[b[i].argmax()],ends[w[i].argmax()],*w[i],*np.round(u[i],6)])
                for f,addr,j,p,k in rows:
                    index=names.index(p)
                    forecasts.append([src,addr,j,int(index<14),p,ends[k],ends[u[index].argmax()],ends[b[index].argmax()],round(u[index,k],6)])
            if src!='open56':
                report.append([src,'other',task,*gains(total[:,14:],u[14:],b[14:]),'-','-'])
                for g in 'kth':
                    ii=[i for i in range(14,len(names)) if names[i].endswith(g)]
                    if ii:new.append([src,g,task,*gains(total[:,ii],u[ii],b[ii])])
    for kind in ['cross','e','d']:
        u,b=colpred(train,kind)
        for src,(_,_,v,_) in input_data.items():
            report.append([src,'columns',kind,*gains(v[:,:14,:4].transpose(0,2,1),u,b),'-','-'])
    fields='data scope task n levels hits base_hits gain_bits CI_low CI_high macro_bits'
    tsv('scores.tsv',fields+' ge total',report)
    tsv('new.tsv',fields,new)
    tsv('folds.tsv','data stem guess base_guess mode '+' '.join(['count_'+s for s in ends]+['p_'+s for s in ends]),folds)
    tsv('predict.tsv','data line slot one_of_14 start true_end guess base_guess assigned_prob',forecasts)
    print(*(str(r) for r in report),sep='\n')
    print('By terminal character')
    print(*new[:6],sep='\n')
    for s in 'kth':
        v=train[cat==s].sum(axis=0)
        print(s,v,round(v[2:4].sum()/v[:4].sum(),5))
if __name__=='__main__':main()
