"""Retrospective bounds on the effect of segment vocabulary."""
from assess import *
from model import vocab,arrays

def min_inside(text,g,V,keep=False):
    a=[0]+[len(text)]*len(text)
    last=0
    for j in range(1,len(a)):
        inner=int(j<len(text) and g[j-1]=='-')
        a[j]=inner+min(a[i] for i in range(max(j-10,last),j) if text[i:j] in V)
        if keep and not inner:last=j
    return a[-1]

def example(ed,rr):
    units=Counter();examples=defaultdict(list)
    for r in rr:
        t=r['text']; y=r['g']!='-'; m=r['m']['hidden']
        for i,j in sorted(spans(y)):
            w=t[i:j]
            a=[v for v in range(i+1,j) if m[v-1]]
            if a:
                label=('split',w,' '.join(t[u:v] for u,v in zip([i]+a,a+[j])))
                units[label]+=1;examples[label].append((r['id'],i+1))
        for i,j in sorted(spans(m)):
            a=[v for v in range(i+1,j) if y[v-1]]
            if a:
                label=('join',' '.join(t[u:v] for u,v in zip([i]+a,a+[j])),t[i:j])
                units[label]+=1;examples[label].append((r['id'],i+1))
    out=[]
    for k,n in units.most_common():
        if n<3:continue
        out.append(dict(ed=ed,kind=k[0],source=k[1],model=k[2],n=n,
            leaves=len(set(f.split('.')[0][:-1] for f,i in examples[k])),
            example=' '.join(f'{f}@{i}' for f,i in examples[k][:6])))
    return out

def capacity(ed):
    rr=data(ed)
    stats=[]
    for k,size in ([('hidden',512),('large',2048)] if ed!='toy' else [('hidden',512)]):
        V=set(vocab(arrays(ed,'train'),size))
        avail=total=upper=exact=valid=minimum=preserve=missed=inside=vit=0
        for r in rr:
            t=r['text'];g=r['g'];y=g!='-';m=r['m'][k]
            Ws=spans(y); Ms=spans(m)
            total+=len(Ws)
            avail+=sum(t[i:j] in V for i,j in Ws)
            exact+=len(Ms&Ws)
            upper+=sum(t[i:j] in V for i,j in Ms&Ws)
            valid+=int(all(t[i:j] in V for i,j in Ms))
            lo=min_inside(t,g,V)
            minimum+=lo;preserve+=min_inside(t,g,V,True)
            missed+=int((~m&y).sum());inside+=int((m&~y).sum())
            if k=='hidden':
                path=r['m']['viterbi']
                assert all(t[i:j] in V for i,j in spans(path))
                assert (path&~y).sum()>=lo
                vit+=int((path&~y).sum())
        stats.append(dict(ed=ed,size=size,words=total,in_vocab=avail,exact=exact,legal_exact=upper,
             lines=len(rr),legal_masks=valid,missed=missed,inside=inside,min_inside=minimum,
             min_keep_all=preserve,inside_viterbi=vit if k=='hidden' else ''))
    return stats,example(ed,rr)

if __name__=='__main__':
    tables=[capacity(ed) for ed in ['ZL','IT','toy']]
    for name,group in zip(('capacity','patterns'),zip(*tables)):
        write(D/f'out/{name}.tsv',[v for a in group for v in a])
