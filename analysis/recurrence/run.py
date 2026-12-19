from baseline import *
def sigmoid(z):return 1/(1+np.exp(-z))
def seq(rows,y,z,scope,shared=False):
    # Three fixed transition matrices: identity, slow and fast reset.
    shifts=np.array([-1.5,-.75,0,.75,1.5])
    pi=np.array([1.,4,6,4,1])/16
    hazards=np.array([0,.05,.25])[:,None]
    emit=sigmoid(z[:,None]+shifts)
    out=[];state={}
    for i,r in enumerate(rows):
        unit=r['page'] if scope=='page' else (r['page'],r['line']) if scope=='line' else r['segment']
        k=None if shared else r['kind']
        if k not in state or state[k][0]!=unit:
            state[k]=(unit,np.tile(pi,(3,1)),0,0.,0.,0)
        _,w,a,g,h,n=state[k]
        pred=w@emit[i]
        # Fixed-state automaton moves towards the last surprise, clipped to 7 states.
        base=sigmoid(z[i])
        out.append([*pred,sigmoid(z[i]+.25*a),sigmoid(z[i]+g/(2+h)),sigmoid(z[i]+.75*(1-2*(n%2)))])
        b=y[i]
        w*=emit[i] if b else 1-emit[i]
        w/=w.sum(1,keepdims=True)
        w=w*(1-hazards)+hazards*pi
        a=max(-3,min(3,a+int(np.sign(b-base))*(abs(b-base)>.5)))
        state[k]=(unit,w,a,g+b-base,h+base*(1-base),n+int(b))
    return np.array(out).T
def metrics(y,p):
    return -np.log2(np.where(y,p,1-p)),((p>=.5)==y)*1.
def evaluate(book,rows,y,qs,p,name,ref,reference='base'):
    loss,hit=metrics(y,p)
    l0,a0=metrics(y,ref)
    for k in ('QD','Q','D'):
        t=np.array([r['kind'] in k for r in rows])
        d=np.column_stack([l0-loss,hit-a0,np.ones(len(y))])
        block=np.array([d[(qs==q)&t].sum(0) for q in sorted(set(qs))])
        b=block[np.random.default_rng(70).integers(len(block),size=(5000,len(block)))].sum(1)
        ci=np.quantile(b[:,:2]/b[:,2:], [.025,.975],axis=0).T.ravel()
        scores.append([book,k,name,reference,sum(t),round(loss[t].mean(),6),round(hit[t].mean(),6),int((hit-a0)[t].sum()),*np.round([*d[t,:2].mean(0),*ci],6)])
        if k=='QD':
            for j in range(4):
                f=np.array([fold(q)==j for q in qs])
                folds.append([book,name,reference,j,sum(f),*np.round(d[f,:2].mean(0),6)])
scores=[];folds=[]
for book in ('ZL','IT'):
    rows=read('modifiers/'+book+'.tsv')
    y=np.array([int(r['bit']) for r in rows]);qs=np.array([r['quire'] for r in rows])
    z=logistic(list(features(rows)),[0],qs,y)
    base=sigmoid(z)
    assert abs(metrics(y,base)[1].mean()-dict(ZL=.743756,IT=.751002)[book])<1e-6
    models={'base':base}
    for scope in ('page','segment','line','shared'):
        p=seq(rows,y,z,'page' if scope=='shared' else scope,scope=='shared')
        for label,v in zip(('static','slow','fast','counter','local','parity'),p):
            models[scope+'_'+label]=v
    for name,p in models.items():evaluate(book,rows,y,qs,p,name,base)
    for label in ('static','local','counter','fast','segment'):
        ref='page_'+label if label!='segment' else 'segment_slow'
        evaluate(book,rows,y,qs,models['page_slow'],'page_slow',models[ref],ref)
    # Test causality with scores and observed context held fixed.
    flipped=y.copy();flipped[100:]=1-flipped[100:]
    assert np.allclose(seq(rows[:150],flipped[:150],z[:150],'page')[:,:101],seq(rows[:150],y[:150],z[:150],'page')[:,:101])
    labels=['base','page_static','page_slow','page_local','segment_slow','line_slow']
    save(book+'.tsv','page line word kind bit '+' '.join(labels),[[r['page'],r['line'],r['word'],r['kind'],y[i],*[round(models[m][i],7) for m in labels]] for i,r in enumerate(rows)])
save('scores.tsv','book kind model reference n bits accuracy netHits gain deltaAcc gainLow gainHigh accLow accHigh',scores)
save('folds.tsv','book model reference fold n gain deltaAcc',folds)
