"""Supplementary controls on reciprocal shape ranks and short text samples.
All comparisons in this module are post hoc. See FACING.md.
"""
from neighbors import features, linguistic, distance
from sources import *
from plume import IT
from wordform import VOC
from facing import table
from math import comb, sqrt, fsum
import numpy as np
Q='f65v'
R='f57r'
def vocab(path,join):
    by=defaultdict(Counter)
    for line in path.read_text().splitlines():
        m=re.match(r'<(\w+)\.\d+,[^>]P[^>]*>\s*(.*)',line)
        if not m:continue
        p,t=m.groups()
        t=re.sub(r'<![^>]*>|<[%$]>','',t).translate(str.maketrans('','','{}\''))
        if join:t=t.replace(',','')
        for w in re.split(r'[.,]|<->',t):
            if re.fullmatch('[a-z]+',w):by[p][w]+=1
    return by
def rankings(ps,M):
    # Rows are queries. All candidates on the query sheet are excluded.
    sheets=np.array([fol(p)['bifolio'] for p in ps])
    for i,p in enumerate(ps):
        js=np.argsort(M[i],kind='stable')
        js=js[(sheets[js]!=sheets[i]) & np.isfinite(M[i,js])]
        yield {j:r for r,j in enumerate(js,1)}
def reverse(ps,ms):
    t=ps.index(Q)
    for key in ('mean','adjusted','fair','paper','high','short','units','pairs','n_words'):
        rr=list(rankings(ps,ms[key]))
        for i,k in rr[t].items():
            f=fol(ps[i])
            yield dict(metric=key,ref=ps[i],hand=f['hand'],sheet=f['bifolio'],language=f['language'],section=f['section'],
                       forward=k,n_forward=len(rr[t]),backward=rr[i][t],n_backward=len(rr[i]),distance=round(float(ms[key][t,i]),7),
                       top5_as_ref=sum(r.get(i,300)<=5 for r in rr),top5_as_target=sum(r.get(t,300)<=5 for r in rr))
@lru_cache(None)
def root(n,k,cap=40):
    """E[sqrt(count / cap)] under a simple random subset without replacement."""
    if n<cap:return float('nan')
    return fsum(sqrt(i/cap)*comb(k,i)*comb(n-k,cap-i) for i in range(max(1,cap-n+k),min(k,cap)+1))/comb(n,cap)
def to_matrix(ps,by,limit=False):
    vocab=sorted(set(w for p in ps for w in by[p]))
    j={w:i for i,w in enumerate(vocab)}
    a=np.zeros((len(ps),len(vocab)))
    for i,p in enumerate(ps):
        n=by[p].total()
        if n<(40 if limit else 1):a[i]=np.nan;continue
        for w,k in by[p].items():
            a[i,j[w]]=root(n,k) if limit else sqrt(k/n)
    # For two independently sampled pages, the two squared norms are exactly 1.
    # This operation only uses cross-products. The diagonal is never ranked.
    return np.maximum(0,2-2*(a@a.T))
def order(ps,i,M):
    d=np.round(M[i],12)
    take=[j for j in range(len(ps)) if np.isfinite(d[j]) and fol(ps[i])['bifolio']!=fol(ps[j])['bifolio']]
    if not take:return {}
    return {j:1+sum(d[t]<d[j] for t in take) for j in take}
def direct(ps,src,counts,base):
    t=ps.index(Q);v=ps.index(R)
    for mode in ('all','at_least3','minus4','at_least3_minus4','take40')+tuple('omit_'+w for w in sorted(base)):
        cuts=set(VOC) if 'minus4' in mode else set()
        if mode.startswith('omit_'):cuts={mode[5:]}
        short=mode.startswith('at_least3')
        data={p:Counter({w:n for w,n in counts[p].items() if w not in cuts and (not short or len(w)>=3)}) for p in ps}
        M=to_matrix(ps,data,mode=='take40')
        x=order(ps,t,M);y=order(ps,v,M)
        words=sorted(set(data[Q])&set(data[R]))
        yield dict(source=src,rule=mode,n65=data[Q].total(),n57=data[R].total(),types=len(words),both=','.join(words),
                   rank57=x.get(v,''),eligible57=len(x),rank65=y.get(t,''),eligible65=len(y),
                   d=round(float(M[t,v]),8) if v in x else '',best65=','.join(ps[i]for i in x if x[i]==1),
                   best57=','.join(ps[i]for i in y if y[i]==1))
def mean_by_sheet(ps,ix,d):
    group=defaultdict(list)
    for j in ix:group[fol(ps[j])['bifolio']].append(d[j])
    return fsum(fsum(t)/len(t) for t in group.values())/len(group) if group else None
def nearest(ps,ix,d):
    lo=min((round(float(d[j]),12) for j in ix),default=-1)
    return [ps[j]for j in ix if round(float(d[j]),12)==lo]
def herbs(ps,D,source,full,balanced):
    ids=[i for i,p in enumerate(ps) if fol(p)['section']=='H' and (fol(p)['language']in ('A','B') or p==Q)]
    for i in ids:
        p=ps[i];f=fol(p)
        for condition in ('all','B'):
            if condition=='B' and f['language']!='B' and p!=Q:continue
            for key,mat in (('all',full),('take40',balanced)):
                ix=[j for j in ids if fol(ps[j])['language']in (('A','B') if condition=='all' else ('B',)) and
                    fol(ps[j])['bifolio']!=f['bifolio'] and np.isfinite(mat[i,j])]
                if not ix:continue
                a=nearest(ps,ix,D[i]);b=nearest(ps,ix,mat[i])
                rec=dict(source=source,sample=key,p=p,h=f['hand'],sheet=f['bifolio'],lang=f['language'],pool=condition,eligible=len(ix),
                         shape=','.join(a),words=','.join(b),match=int(bool(set(a)&set(b))))
                for label in ('A','B','2','3','5'):
                    sub=[j for j in ix if fol(ps[j])['hand' if label.isdigit() else 'language']==label]
                    rec['sheets_'+label]=len(set(fol(ps[j])['bifolio']for j in sub))
                    for metric,v in [('shape',D[i]),('words',mat[i])]:
                        rec[metric+'_'+label]=round(mean_by_sheet(ps,sub,v),7) if sub else ''
                yield rec
def run():
    ps,ms=features()
    write(OUT/'facing.tsv',table(ps,ms))
    write(OUT/'reciprocal.tsv',reverse(ps,ms))
    ex={p:linguistic(p)['n_words'] for p in ps}
    assert np.allclose(to_matrix(ps,ex),ms['n_words'],atol=1e-10)
    words=[];comparisons=[];summary=[]
    for src,by in [('Explorer',ex),('ZL',vocab(ZL,False)),('IT',vocab(IT,False)),('ZL_join',vocab(ZL,True)),('IT_join',vocab(IT,True))]:
        common=ex[Q]&ex[R]
        comparisons.extend(direct(ps,src,by,common))
        summary.extend(herbs(ps,ms['mean'],src,to_matrix(ps,by),to_matrix(ps,by,True)))
        for w in sorted(common):
            row=dict(source=src,word=w,f65v=by[Q][w],f57r=by[R][w])
            for k,sub in [('all',ps),('herbal_A',[p for p in ps if fol(p)['section']=='H'and fol(p)['language']=='A']),
                          ('herbal_B',[p for p in ps if fol(p)['section']=='H'and fol(p)['language']=='B'])]:
                others=[p for p in sub if fol(p)['bifolio'] not in ('H1','H2') and by[p]]
                row[k+'_n']=len(others);row[k+'_with']=sum(w in by[p]for p in others)
            words.append(row)
    write(OUT/'shared_words.tsv',words)
    write(OUT/'shared_test.tsv',comparisons)
    write(OUT/'herbal_test.tsv',summary)
if __name__=='__main__':run()
