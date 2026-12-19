from pathlib import Path
import numpy as np,sys,csv,json
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage52'))
from records import records,abc
rng=np.random.default_rng(540)
fold={int(r['folio']):int(r['fold']) for r in csv.DictReader(open(D.parent/'stage53/folds.tsv'),delimiter='\t')}
letters=abc[2:]
pos=['first','inner','last','single']
features=[p+'_'+a for p in pos for a in letters]
def table(file,cols):
    t=csv.writer((D/file).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
def norm(a):return a/a.sum(-1,keepdims=True)
def soft(a):return norm(np.exp(a-a.max(1,keepdims=True)))
def profile(words):
    x=np.zeros((4,len(letters)),int)
    for w in words:
        for i,c in enumerate(w):
            j=3 if len(w)==1 else 0 if i==0 else 2 if i==len(w)-1 else 1
            x[j,letters.index(c)]+=1
    return x.ravel()
tensor=table('tensor.tsv','book hand section language page paragraph global_id position glyph before after')
def load(book):
    groups=defaultdict(list);info={}
    for r,d,t,s in records(book):
        if not d['global_par'] or r.hand=='-':continue
        k=d['global_par']
        groups[k].extend(w for w in r.words if w)
        info[k]=(r.hand,r.ill,r.lang,r.p,d['paragraph'],k,d['folio'] or 85)
    meta=[];A=[];B=[]
    for k,w in groups.items():
        h,ill,lang,page,par,num,f=info[k]
        if len(w)<16:continue
        u=profile(w[:len(w)//2]);v=profile(w[len(w)//2:])
        assert (u+v).sum()==sum(map(len,w))
        for i in np.flatnonzero(u+v):
            tensor.writerow([book,h,ill,lang,page,par,num,pos[i//19],letters[i%19],u[i],v[i]])
        meta.append((h,ill,lang,page,str(par),str(num),str(f),str(fold[f])))
        A.append(u);B.append(v)
    return np.array(meta),np.array(A,float),np.array(B,float)
data={b:load(b) for b in ['ZL','IT']}
M,A,B=data['ZL']
X=A+B
ks=[2,4,8,16]
# KL-NMF, normalized rows; mild global prior for component profiles.
def nmf(x,k):
    p=norm(x.sum(0)+.5)
    best=-np.inf
    for _ in range(3):
        W=norm(rng.random((len(x),k)))
        H=norm(p*rng.gamma(2,1,(k,x.shape[1])))
        for step in range(100):
            r=x/(W@H)
            H=norm(H*(W.T@r)+48*p)
            W=norm(W*((x/(W@H))@H.T)+.4)
        ll=(x*np.log(W@H)).sum()
        if ll>best:best=ll;result=W,H
    return result
def infer(a,H):
    w=np.full((len(a),len(H)),1/len(H))
    for _ in range(50):w=norm(w*((a/(w@H))@H.T)+.4)
    return w
# Discrete mixture model: one multinomial per paragraph.
def mixture(x,k):
    p=norm(x.sum(0)+.5)
    best=-np.inf
    for _ in range(5):
        h=norm(x[rng.choice(len(x),k,replace=False)]+80*p)
        prior=np.ones(k)/k
        for step in range(60):
            resp=soft(x@np.log(h).T+np.log(prior))
            prior=norm(resp.sum(0)+1)
            h=norm(resp.T@x+80*p)
        ll=np.logaddexp.reduce(x@np.log(h).T+np.log(prior),axis=1).sum()
        if ll>best:best=ll;result=h,prior,resp
    return result
def static(train,meta,test):
    p=norm(train.sum(0)+.5)
    sums=defaultdict(lambda:np.zeros(len(features)))
    for m,v in zip(meta,train):
        for k in [m[0],tuple(m[:3])]:sums[k]+=v
    hands=np.array([norm(sums[m[0]]+400*p) for m in test])
    fixed=np.array([norm(sums[tuple(m[:3])]+400*q) for m,q in zip(test,hands)])
    return np.broadcast_to(p,fixed.shape),hands,fixed
def predict(train,meta,test,a):
    glob,hands,fixed=static(train,meta,test)
    out={'global':glob,'hand':hands,'fixed':fixed,'local':norm(a+200*fixed)}
    for k in ks:
        _,H=nmf(train,k)
        w=infer(a,H)
        mix=w@H
        out['nmf'+str(k)]=mix
        out['blend'+str(k)]=(fixed+mix)/2
        h,prior,resp=mixture(train,k)
        weights=defaultdict(lambda:np.zeros(k))
        for m,v in zip(meta,resp):weights[tuple(m[:3])]+=v
        pr=norm(np.array([weights[tuple(m[:3])]+10*prior for m in test]))
        out['static'+str(k)]=pr@h
        post=soft(a@np.log(h).T+np.log(pr))
        out['state'+str(k)]=post@h
        out['mixstate'+str(k)]=(fixed+post@h)/2
        out['hard'+str(k)]=h[post.argmax(1)]
    return out
allpred={b:{} for b in data}
for j in range(3):
    train=M[:,-1]!=str(j)
    mm=[];aa=[]
    for b,(m,a,v) in data.items():
        t=m[:,-1]==str(j)
        mm.append(m[t]);aa.append(a[t])
    pred=predict(X[train],M[train],np.vstack(mm),np.vstack(aa))
    start=0
    for b,mt in zip(data,mm):
        m,a,v=data[b]
        t=m[:,-1]==str(j)
        for key,p in pred.items():
            allpred[b].setdefault(key,np.zeros_like(a))[t]=p[start:start+len(mt)]
        start+=len(mt)
    print('fold',j,train.sum())
scores=table('scores.tsv','book model paragraphs signs loss gain_fixed lo hi')
paired=table('paired.tsv','book model pages paragraphs gain_other lo hi p')
detail=table('paragraphs.tsv','book page par hand section lang signs fixed local nmf4 blend4 state4 hard4 blend16 mixstate16')
for b,(m,a,v) in data.items():
    out=allpred[b]
    assert all(np.allclose(p.sum(1),1) for p in out.values())
    loss={key:-(v*np.log2(p)).sum(1) for key,p in out.items()}
    f=m[:,-2]
    def ci(delta,n,f):
        ids,inv=np.unique(f,return_inverse=True)
        boot=rng.integers(len(ids),size=(5000,len(ids)))
        return np.percentile(np.bincount(inv,weights=delta)[boot].sum(1)/np.bincount(inv,weights=n)[boot].sum(1),[2.5,97.5])
    n=v.sum(1)
    for i,r in enumerate(m):
        detail.writerow([b,r[3],r[4],*r[:3],int(n[i]),*[loss[key][i]/n[i] for key in ['fixed','local','nmf4','blend4','state4','hard4','blend16','mixstate16']]])
    for key,l in loss.items():
        delta=loss['fixed']-l
        scores.writerow([b,key,len(m),int(n.sum()),l.sum()/n.sum(),delta.sum()/n.sum(),*ci(delta,n,f)])
    ids,inv,cnt=np.unique(m[:,3],return_inverse=True,return_counts=True)
    mask=cnt[inv]>=2
    ii=np.flatnonzero(mask)
    ii=ii[np.argsort(inv[ii],kind='stable')]
    perm=np.array([np.argsort(inv[ii]+rng.random(len(ii))) for _ in range(999)])
    for key in ['local','nmf4','blend4','state4','hard4','state2','state8','state16','blend16','mixstate16']:
        costs=-v[ii]@np.log2(out[key][ii]).T
        dif=np.empty(len(ii))
        for g in np.unique(inv[ii]):
            ix=np.flatnonzero(inv[ii]==g)
            dif[ix]=(costs[np.ix_(ix,ix)].sum(1)-costs[ix,ix])/(len(ix)-1)-costs[ix,ix]
        alt=costs[np.arange(len(ii)),perm].sum(1)
        p=(1+sum(alt<=costs.trace()+1e-8))/1000
        paired.writerow([b,key,len(set(inv[ii])),len(ii),dif.sum()/n[ii].sum(),*ci(dif,n[ii],f[ii]),p])
# Descriptive factorization of all ZL paragraphs, separate from forecasting.
centered=norm(X)-norm(X).mean(0)
u,s,vt=np.linalg.svd(centered,full_matrices=False)
assert np.allclose((u*s)@vt,centered)
sv=table('svd.tsv','axis share cumulative positive negative')
for i,r in enumerate(vt):
    sv.writerow([i+1,s[i]**2/(s@s),s[:i+1]@s[:i+1]/(s@s),','.join(features[j] for j in r.argsort()[:-5:-1]),','.join(features[j] for j in r.argsort()[:4])])
extra=table('contrasts.tsv','book contrast gain lo hi')
for b,(m,a,v) in data.items():
    out=allpred[b]
    n=v.sum(1)
    for k in ['local','mixstate16','state16','hard16','blend8']:
        diff=(v*np.log2(out['blend16']/out[k])).sum(1)
        extra.writerow([b,'blend16_vs_'+k,diff.sum()/n.sum(),*ci(diff,n,m[:,-2])])
    print(b,len(m),n.sum())
W,H=nmf(X,16)
np.savez(D/'factors.npz',svd_left=u,svd_values=s,svd_right=vt,mean=norm(X).mean(0),weights=W,profiles=H,features=features,metadata=M)
weights=table('weights.tsv','page par hand section language '+' '.join('C'+str(i+1) for i in range(16)))
components=table('components.tsv','component top_enriched '+' '.join('hand'+h for h in '12345'))
for r,w in zip(M,W):weights.writerow([r[3],r[4],*r[:3],*w])
for j,h in enumerate(H):
    top=(h-norm(X.sum(0))).argsort()[:-6:-1]
    components.writerow([j+1,','.join(features[i] for i in top),*[W[M[:,0]==hand,j].mean() for hand in '12345']])
# Matched separations across and inside paragraph boundaries.
boundary=table('boundary.tsv','book trim pairs leaves inside across difference lo hi')
individual=table('byhand.tsv','book hand paragraphs pages gain_fixed gain_other')
for b,(m,a,v) in data.items():
    out=allpred[b]
    seq=defaultdict(list)
    for r,d,t,s0 in records(b):
        if d['global_par']:seq[str(d['global_par'])].extend(w for w in r.words if w)
    def cos(w,z):
        x,y=profile(w),profile(z)
        return x@y/(np.linalg.norm(x)*np.linalg.norm(y))
    for trim in [0,2,4]:
        vals=[];leaves=[]
        for r,t in zip(m,m[1:]):
            if r[3]!=t[3] or int(t[4])!=int(r[4])+1:continue
            u,w=seq[r[5]],seq[t[5]]
            if min(len(u),len(w))<16+4*trim:continue
            left=u[len(u)-trim-8:len(u)-trim]
            right=w[trim:trim+8]
            earlier=u[len(u)-16-3*trim:len(u)-8-3*trim]
            later=w[8+3*trim:16+3*trim]
            assert all(len(q)==8 for q in [left,right,earlier,later])
            vals.append([.5*(cos(earlier,left)+cos(right,later)),cos(left,right)])
            leaves.append(r[-2])
        vals=np.array(vals);diff=vals[:,0]-vals[:,1]
        boundary.writerow([b,trim,len(vals),len(set(leaves)),*vals.mean(0),diff.mean(),*ci(diff,np.ones(len(vals)),np.array(leaves))])
    for h in '12345':
        mask=m[:,0]==h
        gain=(v[mask]*np.log2(out['blend16'][mask]/out['fixed'][mask])).sum()/v[mask].sum()
        diff=n=pages=0
        for page in set(m[mask,3]):
            ix=np.flatnonzero(mask&(m[:,3]==page))
            if len(ix)<2:continue
            costs=-v[ix]@np.log2(out['blend16'][ix]).T
            diff+=(costs.sum()-costs.trace())/(len(ix)-1)-costs.trace()
            n+=v[ix].sum()
            pages+=1
        individual.writerow([b,h,sum(mask),pages,gain,diff/n if n else 'NA'])
transfer=table('transfer.tsv','book hand paragraphs gain_fixed lo hi')
totals={b:np.zeros(len(m)) for b,(m,a,v) in data.items()}
for j in range(3):
    for h in '12345':
        train=M[:,-1]!=str(j)
        _,H=nmf(X[train&(M[:,0]!=h)],16)
        for b,(m,a,v) in data.items():
            ix=(m[:,-1]==str(j))&(m[:,0]==h)
            if not ix.any():continue
            base=allpred[b]['fixed'][ix]
            q=(base+infer(a[ix],H)@H)/2
            totals[b][ix]=(v[ix]*np.log2(q/base)).sum(1)
for b,(m,a,v) in data.items():
    for h in [*'12345','pool']:
        ix=m[:,0]==h if h!='pool' else np.ones(len(m),bool)
        diff=totals[b][ix];n=v[ix].sum(1)
        transfer.writerow([b,h,sum(ix),diff.sum()/n.sum(),*ci(diff,n,m[ix,-2])])
