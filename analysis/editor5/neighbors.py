"""Label-free nearest pages in a common fixed cohort. No hand names enter distance."""
from leaf import *
METRICS=('mean','fair','curve','paper','adjusted','closed','high','short','units','pairs','n_words')
def distance(X):
    K=X@X.T
    return np.maximum(0,np.diag(K)[None,:]+np.diag(K)[:,None]-2*K)
def linguistic(p):
    f=fol(p);words=defaultdict(list)
    for wi,g,*_ in f['glyphs']:
        w=f['words'][wi]
        if f['lines'][w[1]][1]!='P' or '?' in w[3]:continue
        words[w[0]].append(g)
    flat=[a for v in words.values() for a in v]
    pairs=[]
    for run in words.values():
        seq=['#']+run+['#']
        pairs.extend(zip(seq,seq[1:]))
    return dict(units=Counter(flat),pairs=Counter(pairs),n_words=Counter([''.join(v)for v in words.values()]))
def language_matrices(ps):
    token=[linguistic(p)for p in ps]
    for k in ('units','pairs','n_words'):
        order=sorted(set(x for d in token for x in d[k]))
        J={a:j for j,a in enumerate(order)}
        m=np.zeros((len(ps),len(J)))
        for i,t in enumerate(token):
            for a,f in t[k].items():m[i,J[a]]=f
        yield k,distance(np.sqrt(m/m.sum(axis=1,keepdims=True)))
def features():
    _,Z=prepare();rows=read(OUT/'leaf_index.tsv')
    raw=np.load(IN/'contours.npz')['f']
    loops={int(r['index']):i for i,r in enumerate(read(OUT/'loops.tsv'))}
    L=np.load(IN/'loops.npz')['f']
    group=defaultdict(lambda:defaultdict(list))
    for i,r in enumerate(rows):
        if r['g']!='n':group[r['p']][r['g']].append(i)
    G=('k','t')+SMALL
    ps=sorted(p for p,r in group.items() if min(len(r.get(g,[]))for g in G)>=2 and sum(len(r.get(g,[]))for g in SMALL)>=20)
    base=np.zeros((len(ps),len(ps)))
    results={k:base.copy() for k in METRICS}
    for g in G:
        ids=[group[p][g]for p in ps]
        ii=np.concatenate(ids)
        ix=np.array([int(rows[i]['index']) for i in ii]);A=Z[ix].astype(float)
        B=np.stack([L[loops[i]]if i in loops else z for i,z in zip(ix,A)]) if g=='k' else A
        curve=raw[ii,:78].astype(float)
        aux=nuisance(raw[ii],np.array([float(rows[i]['xh'])for i in ii]))
        fit=np.array([rows[i]['sheet'] not in ('H2','M3') for i in ii])
        X=aux-aux[fit].mean(axis=0)
        coeff=np.linalg.solve(X[fit].T@X[fit]/fit.sum()+.08*np.eye(X.shape[1]),X[fit].T@A[fit]/fit.sum())
        residual=A-X@coeff
        weight=.25 if g in ('k','t') else .1
        cut=np.cumsum([len(x)for x in ids])[:-1]
        for mode,mat in (('mean',A),('closed',B),('curve',curve),('adjusted',residual),('paper',aux[:,:7])):
            samples=np.split(mat,cut,axis=0)
            means=np.stack([t.mean(axis=0)for t in samples])
            tot=np.var(mat,axis=0).sum()
            dist=distance(means)/tot
            results[mode]+=weight*dist
            if mode=='mean':
                corrections=np.array([np.var(t,axis=0,ddof=1).sum()/len(t) for t in samples])/tot
                results['fair']+=weight*(dist-corrections[:,None]-corrections[None,:])
                results['high' if g in ('k','t') else 'short']+=2*weight*dist
    results.update(language_matrices(ps))
    return ps,results
def report(ps,results):
    stat=[];peers=[];lst=[]
    f=[fol(p)for p in ps]
    for i,p in enumerate(ps):
        h=f[i]['hand']
        for k,M in results.items():
            for restriction in ('sheet','quire'):
                key='bifolio' if restriction=='sheet' else 'quire'
                near=[j for j in np.argsort(M[i],kind='stable') if f[j][key]!=f[i][key]]
                same=next((i+1 for i,j in enumerate(near)if f[j]['hand']==h),'')
                fifth=next((i+1 for i,j in enumerate(near)if f[j]['hand']=='5'),'')
                one=near[0];top=Counter(f[j]['hand']for j in near[:5])
                common=top.most_common(1)[0][0]
                stat.append(dict(p=p,h=h,sheet=f[i]['bifolio'],mode=k,exclude=restriction,N=len(near),first=ps[one],firsthand=f[one]['hand'],vote=common,agree=top[h],same=same,fifth=fifth))
                if p in FOCUS:
                    for m,j in enumerate(near,1):
                        if m<=10 or f[j]['hand']=='5' or (p=='f65v' and (f[j]['bifolio']=='Q2' or ps[j]=='f82v')):
                            peers.append(dict(p=p,mode=k,exclude=restriction,rank=m,ref=ps[j],h=f[j]['hand'],sheet=f[j]['bifolio'],value=round(float(M[i,j]),6)))
    write(OUT/'neighbor_pages.tsv',stat);write(OUT/'neighbor_list.tsv',peers)
    for k in METRICS:
        for h in ('1','2','3','5','ALL'):
            for restriction in ('sheet','quire'):
                sel=[v for v in stat if v['exclude']==restriction and v['mode']==k and (h=='ALL' or h==v['h']) and v['sheet'] not in ('H2','M3')]
                if not sel:continue
                lst.append(dict(mode=k,h=h,exclude=restriction,n=len(sel),same=sum(v['h']==v['firsthand']for v in sel),vote=sum(v['h']==v['vote']for v in sel),similar5=sum(v['firsthand']=='5'for v in sel)))
    write(OUT/'neighbor_quality.tsv',lst)
def run():report(*features())
if __name__=='__main__':run()
