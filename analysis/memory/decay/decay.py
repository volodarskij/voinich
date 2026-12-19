"""Frozen out-of-quire probabilities, independent task histories, no fitting."""
from pathlib import Path
import sys
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'sequence'))
from evaluate import read_probs, write, check, loss, load, LIMITS, NAMES

H = [2,8,32,float('inf')]
A = [1,4,16]
SINGLE = [f'h{h}_a{a}' for h in H for a in A]
METHODS = ['fixed','nodecay','bayes']+SINGLE

def predict(p,y,group):
    """p and y belong to one task. Predictions and weights reset together."""
    assert np.all(np.diff(group)>=0)
    n,k = p.shape
    assert (p>0).all() and np.allclose(p.sum(1),1)
    p = p/p.sum(1,keepdims=True)
    rate = np.exp2(-1/np.array(H))[:,None]
    smooth = np.array(A)[None,:,None]
    z = np.zeros((len(H),k))
    e = np.zeros_like(z)
    w = np.zeros(len(SINGLE))
    out = np.empty((n,len(SINGLE),k))
    adaptive = np.empty_like(p)
    for i,base in enumerate(p):
        if i==0 or group[i]!=group[i-1]:
            z.fill(0)
            e.fill(0)
            w.fill(1/len(w))
        raw = base*(smooth+z[:,None,:])/(smooth+e[:,None,:])
        u = raw.reshape(len(SINGLE),k)
        u /= u.sum(1,keepdims=True)
        out[i] = u
        adaptive[i] = w@u
        # First use of y[i] is AFTER saving the distributions.
        w *= u[:,y[i]]
        w /= w.sum()
        z *= rate
        z[:,y[i]] += 1
        e *= rate
        e += base
    first = np.r_[True,np.diff(group)!=0]
    assert np.allclose(out[first],p[first,None,:]) and np.allclose(adaptive[first],p[first])
    return dict(fixed=out.mean(1),nodecay=out[:,-len(A):].mean(1),bayes=adaptive,
                **{name:out[:,j] for j,name in enumerate(SINGLE)})

def verify():
    rng = np.random.default_rng(108)
    for k in (2,4):
        p = rng.random((23,k)); p /= p.sum(1,keepdims=True)
        y = rng.integers(k,size=len(p))
        g = np.arange(len(p))//13
        ref = predict(p,y,g)
        for t in range(len(p)):
            alt = y.copy()
            alt[t:] = (alt[t:]+1)%k
            r = predict(p,alt,g)
            for m in METHODS:
                assert np.array_equal(ref[m][:t+1],r[m][:t+1])
            past = np.flatnonzero(g[:t]==g[t])
            for h in H:
                for a in A:
                    w = np.exp2(-(t-1-past)/h)
                    u = p[t]*(a+w@np.eye(k)[y[past]])/(a+w@p[past])
                    assert np.allclose(ref[f'h{h}_a{a}'][t],u/u.sum())
        r = predict(p[13:],y[13:],g[13:])
        assert all(np.array_equal(ref[m][13:],r[m]) for m in METHODS)

def run(ed,metrics,comparisons,byq,borders,examples):
    d = load(ed)
    arrays = read_probs(ed)
    for t,name in enumerate(NAMES):
        m = d['task']==t
        ix = np.flatnonzero(m)
        cols = slice(2,None) if t else slice(None,2)
        y = d['y'][m]-2*t
        q = d['q'][m]
        base = arrays['base'][0,m,cols]
        assert y.min()>=0 and y.max()<base.shape[1]
        assert np.allclose(arrays['base'][:,m,cols],base)
        scope = {k:d[k][m] for k in LIMITS[:4]}
        for g in scope.values():
            assert not np.any((np.diff(g)==0)&(q[1:]!=q[:-1]))
        newpara = np.r_[False,(np.diff(scope['paragraph'])!=0)&(np.diff(scope['page'])==0)]
        active = np.ones(len(y),dtype=bool)
        losses = {'base':loss(y,base)}
        def record(key,p):
            v = losses[key] = loss(y,p)
            metrics.append(dict(edition=ed,task=name,method=key,n=len(y),bits=round(v.mean(),8),
                                 accuracy=round(100*(p.argmax(1)==y).mean(),5),
                                 gain_over_base=round((losses['base']-v).mean(),8)))
        record('base',base)
        for j,(k,g) in enumerate(scope.items()):
            forecasts = predict(base,y,g)
            if k=='page' and t==1:
                for i in np.flatnonzero(newpara):
                    # Independent direct summation for the worked examples.
                    past = np.flatnonzero(g[:i]==g[i])
                    n = np.bincount(y[past],minlength=4)
                    e = base[past].sum(0)
                    alt = base[i]*(n+4)/(e+4)
                    alt /= alt.sum()
                    assert np.allclose(alt,forecasts['hinf_a4'][i])
                    for label,option in enumerate(('','o','y','qo')):
                        examples.append(dict(edition=ed,id=d['id'][ix[i]],word=d['word'][ix[i]],
                            option=d['mask'][ix[i]].replace('*',option),observed=n[label],
                            expected=round(e[label],7),base=round(base[i,label],7),corrected=round(alt[label],7)))
            for kind,p in forecasts.items():record(kind+'_'+k,p)
            for method in ['count','ensemble']:
                record(method+'_'+k,arrays[method][j,m,cols])
        for method in ['fixed','nodecay','bayes','ensemble','count']:
            # The first qualified event of each paragraph has no paragraph history.
            if method in ['fixed','nodecay','bayes']:
                assert np.allclose(losses[method+'_paragraph'][newpara],losses['base'][newpara])
        def compare(before,after,at_border=False):
            sel = newpara if at_border else active
            a,b = losses[before][sel],losses[after][sel]
            k = q[sel]
            tag = dict(edition=ed,task=name,subset='first_new_para' if at_border else 'all',
                       first=before,second=after)
            comparisons.append(dict(**tag,bits_first=round(a.mean(),8),bits_second=round(b.mean(),8),
                                    **check(a-b,k)))
            for key in np.unique(k):
                use = k==key
                byq.append(dict(**tag,q=key,n=use.sum(),gain=round((a-b)[use].mean(),8)))
        for method in ['fixed','bayes','nodecay']:
            p = method+'_page'
            compare('base',p)
            compare(p,'ensemble_page')
            compare(p,'count_page')
            compare(method+'_line',method+'_paragraph')
            compare(p,method+'_section')
        compare('nodecay_page','fixed_page')
        for method in ['fixed','nodecay','bayes','ensemble','count']:
            for at_border in [False,True]:
                compare(method+'_paragraph',method+'_page',at_border)
        for i in np.flatnonzero(newpara):
            fields = ('base','fixed_page','nodecay_page','bayes_page','ensemble_paragraph','ensemble_page')
            borders.append(dict(edition=ed,task=name,q=q[i],prior=d['id'][ix[i-1]],target=d['id'][ix[i]],
                                **{key:round(losses[key][i],7) for key in fields}))

if __name__=='__main__':
    verify()
    metrics,comparisons,byq,borders,examples = [],[],[],[],[]
    for ed in ['ZL','IT']:run(ed,metrics,comparisons,byq,borders,examples)
    for name,rows in [('models',metrics),('contrasts',comparisons),('by_quire',byq),('borders',borders),('examples',examples)]:
        write(HERE/(name+'.tsv'),rows)
