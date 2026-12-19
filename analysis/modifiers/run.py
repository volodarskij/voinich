from pathlib import Path
import sys,csv,math
from collections import defaultdict,Counter
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
def save(name,cols,rows):
    with (D/(name+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t')
        out.writerow(cols.split());out.writerows(rows)

def events(book):
    prev=None; seg=0
    for r in read(book):
        if r.kind not in ('P0','P1') or r.lang not in ('A','B'):
            prev=None;continue
        if not prev or prev.p!=r.p or prev.line+1!=r.line or prev.end or r.start:seg+=1
        for i,w in enumerate(r.words):
            if not w or (i and r.cuts[i-1]!='.'):seg+=1
            if not i or not w or not r.words[i-1] or r.cuts[i-1]!='.':continue
            y=int(w.startswith(('qo','da')))
            b=w[y:]
            if b[0] not in 'oa':continue
            z=r.words[i+1] if i<len(r.cuts) and r.cuts[i]=='.' else ''
            yield (r.q,r.lang,r.p,r.line,i+1,seg,'Q' if b[0]=='o' else 'D',r.words[i-1],b,y,z)
        prev=r

def features(data):
    last={}; feat=[]
    for q,l,p,line,i,s,k,x,b,y,z in data:
        a=x[-1]
        base=[k,(k,l),(k,a),(k,l,a),(k,i==2),(k,x[-2:]),(k,x)]
        shape=[(k,len(b)),b[:2],b[:3],(k,b[-2:]),b,(l,b)]
        past=last.get(s,[])
        history=[];layout=[]
        for j in (1,2,3):
            if len(past)>=j:
                t,v,h=past[-j]
                layout.extend([(j,k,t),(j,k,h==line)])
                history.extend([(j,k,t,v),(j,k,v,h==line)])
        feat.append((base,shape,layout,history))
        last[s]=past[-3:]+[(k,y,line)]
    return feat

# Ridge logistic regression, diagonal scaling and accelerated gradient.
def predict(feat,y,qs,parts):
    ids={};ii=[];jj=[]
    for i,f in enumerate(feat):
        for part in parts:
            for j,c in enumerate(f[part]):
                ii.append(i);jj.append(ids.setdefault((part,j,c),len(ids)))
    ii=np.array(ii);jj=np.array(jj); n=len(y); out=np.zeros(n)
    def forward(w):return np.bincount(ii,w[jj],minlength=n)
    for q in sorted(set(qs)):
        train=qs!=q
        scale=4+np.bincount(jj,train[ii],minlength=len(ids))*.25
        w=v=np.zeros(len(ids))
        for it in range(75):
            err=(1/(1+np.exp(-forward(v)))-y)*train
            g=np.bincount(jj,err[ii],minlength=len(ids))+4*v
            new=v-g/(scale*20)
            v=new+it/(it+3)*(new-w);w=new
        out[~train]=1/(1+np.exp(-forward(w)[~train]))
    return out

def entropy(p):return -p*math.log2(p)-(1-p)*math.log2(1-p)
def loss(y,p):return -np.log2(np.where(y,p,1-p))
def rate(bits,seg):
    c=Counter();total=0
    for i,v in enumerate(bits):
        if not i or seg[i]!=seg[i-1]:h=()
        p=.5
        for j in range(len(h)+1):
            t=h[-j:] if j else ()
            p=(c[t,1]+8*p)/(c[t,None]+8)
            c[t,v]+=1;c[t,None]+=1
        total-=math.log2(p if v else 1-p)
        h=(*h[-3:],v)
    return total/len(bits)

def interval(d,qs):
    a=np.array([[d[qs==q].sum(),sum(qs==q)] for q in sorted(set(qs))])
    b=a[np.random.default_rng(59).integers(len(a),size=(3000,len(a)))].sum(1)
    return np.quantile(b[:,0]/b[:,1],[.025,.975])
def test(book,k,rows,y,p):
    rng=np.random.default_rng(59);n=len(y)
    seg=np.array([r[5] for r in rows])
    groups=defaultdict(list);first={}
    for i,r in enumerate(rows):
        groups[r[2],r[6],r[7][-1]].append(i)
        first.setdefault((r[5],r[3]),i)
    # Shuffle entire (bit, forecast) pairs to preserve residuals.
    idx=np.tile(np.arange(n,dtype=np.int32),(500,1))
    for g in groups.values():
        if len(g)>1:idx[1:,g]=rng.permuted(idx[1:,g],axis=1)
    residual=(y-p)[idx].astype('f')
    bits=y[idx].astype('i1')
    def record(label,v,m):
        null=v[1:];tail=(1+sum(abs(null-null.mean())>=abs(v[0]-null.mean())))/len(v)
        tests.append([book,k,label,m,round(float(v[0]),6),round(float(null.mean()),6),tail])
    for j in range(1,13):
        b=np.flatnonzero(seg[j:]==seg[:-j])+j
        if not len(b):continue
        a=b-j
        record('R'+str(j),(residual[:,a]*residual[:,b]).mean(1),len(b))
        record('bits'+str(j),(bits[:,a]==bits[:,b]).mean(1),len(b))
    a,b=np.array([(i,first[s,t+1]) for (s,t),i in first.items() if (s,t+1) in first]).T
    record('nextLineR',(residual[:,a]*residual[:,b]).mean(1),len(b))
    record('nextLineBits',(bits[:,a]==bits[:,b]).mean(1),len(b))
    for width in (2,3,4):
        a=np.flatnonzero(seg[2*width-1:]==seg[:1-2*width])
        match=np.ones((len(bits),len(a)),bool)
        for j in range(width):match&=bits[:,a+j]==bits[:,a+j+width]
        record('double'+str(width),match.mean(1),len(a))
    # Conditional concentration of following initials with identical current base.
    blocks=defaultdict(list)
    for i,r in enumerate(rows):
        if r[10]:blocks[r[2],r[7][-1],r[8]].append(i)
    pairs=[(i,j) for g in blocks.values() for pos,i in enumerate(g) for j in g[:pos] if y[i]!=y[j]]
    counts=Counter()
    for i,j in pairs:
        if y[j]:i,j=j,i
        counts[rows[i][10][0],rows[j][10][0]]+=1
    for (a,b),c in counts.items():following.append([book,k,a,b,c])
    # Permute within identical matched sets, retain number of variants.
    t=np.zeros(500);m=0
    for g in blocks.values():
        if len(set(y[g]))<2:continue
        m+=len(g)
        u=np.tile(y[g],(500,1));u[1:]=rng.permuted(u[1:],axis=1)
        for a in set(rows[i][10][0] for i in g):
            mask=[rows[i][10][0]==a for i in g]
            t+=((u[:,mask].sum(1)-sum(mask)*u[0].mean())**2).astype(float)
    record('following',t,m)

tests=[];scores=[];following=[]
for book in ('ZL','IT'):
    data=list(events(book))
    assert len(data)==dict(ZL=12773,IT=13976)[book]
    qs=np.array([r[0] for r in data]);y=np.array([r[9] for r in data])
    feat=features(data)
    ps=[predict(feat,y,qs,parts) for parts in ((0,),(0,1),(0,1,2),(0,1,2,3))]
    save(book,'quire lang page line word segment kind left base bit next pLeft pBase pLayout pHistory R',
         [(*r,*[round(p[i],7) for p in ps],round(y[i]-ps[1][i],7)) for i,r in enumerate(data)])
    for k in ('Q','D','QD'):
        take=np.array([r[6] in k for r in data])
        rows=[r for r in data if r[6] in k]
        v=y[take];p=ps[1][take]
        losses=[loss(v,t[take]) for t in ps]
        delta=losses[2]-losses[3]
        scores.append([book,k,len(v),sum(v),*np.round([entropy(v.mean()),rate(v,[r[5] for r in rows]),*[a.mean() for a in losses],delta.mean(),*interval(delta,qs[take])],6)])
        test(book,k,rows,v,p)
save('scores','book stream n ones H0 online4 left base layout history gain low high',scores)
save('tests','book stream test n value null p',tests)
save('following','book stream after1 after0 pairs',following)
