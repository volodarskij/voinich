"""Matched supply comparisons. No assumption of equal numbers of groups per line."""
from sample import *
from functools import lru_cache
import numpy as np
from itertools import groupby
def paired(lines,scheme='para'):
    for _,chapter in groupby(lines,lambda l:l.page):
        panel=list(chapter)
        if scheme=='page':
            p=regular(panel)
            if len(p)>=2:yield p[:2]
        else:
            acc=[]
            for l in panel:
                if l.para or l.kind not in ('P0','P1') or (acc and acc[-1].end):
                    if len(acc)>1:yield acc
                    acc=[]
                if l.kind in ('P0','P1') and (l.para or acc):acc.append(l)
            if len(acc)>1:yield acc
def positions(lines,scheme='para'):
    for chunk in paired(lines,scheme):
        head=chunk[0]
        for j,s in enumerate(head.words):
            if '?' in s:continue
            under=[l for l in chunk[1:] if j<len(l.words) and '?' not in l.words[j]]
            if under:yield head,j,under
codes=('pf','pe','kt','ke','kee')
ends=('ch','sh','a','o','y','other')
groups=(*ends,'five','any')
@lru_cache(None)
def counts(w):
    seq=units(w,True)
    result=np.zeros((len(groups),len(codes)))
    for m in re.finditer(r'([pfkt])(e*)',seq):
        a,b=m.groups()
        k=int(bool(b)) if a in 'pf' else min(4,len(b)+2)
        r=seq[m.end():m.end()+1]
        j='CSaoy'.find(r) if r else -1
        if j<0:j=5
        result[j,k]+=1
        if j<5:result[6,k]+=1
        result[7,k]+=1
    return result
def records(lines,scheme):
    for h,j,ls in positions(lines,scheme):
        a=counts(h.words[j]);b=sum(counts(l.words[j]) for l in ls)/len(ls)
        yield h,j,ls,np.concatenate((a,b),axis=1)
@lru_cache(None)
def draws(k):
    rng=np.random.default_rng(814701+k)
    return rng.multinomial(k,np.full(k,1/k),size=49999).astype(float)
def signs(t):
    z=t[np.abs(t)>1e-10]
    v=np.array([0.])
    for c in z:v=np.concatenate([v+c,v-c])
    return np.mean(v>=t.sum()-1e-7)
def bound(a,b):
    if not a.sum():return ['']*6
    w=draws(len(a))
    numer=(w*b).sum(axis=1);den=(w*a).sum(axis=1)
    rat=np.divide(numer,den,out=np.full_like(numer,np.inf),where=den>0)
    hi=np.quantile(rat,.99,method='higher')
    diff=.5*a-b
    return [b.sum()/a.sum(),hi if np.isfinite(hi) else 'inf',signs(diff),sum(diff>1e-10),sum(diff<-1e-10),int(np.sum(den==0))]
def section(d,ex):
    if ex=='confirm':return [z for z in d if z[0].quire not in PILOT]
    if ex=='pilot':return [z for z in d if z[0].quire in PILOT]
    if ex=='noT':return [z for z in d if z[0].quire not in PILOT+'T']
    if ex.startswith('hand'):return [z for z in d if z[0].hand==ex[4:] and z[0].quire not in PILOT]
    return d
def run():
    stats=[];qs=[];hits=[];test=[]
    for ed in FILES:
        for split in (True,False):
            ls=corpus(ed,split)
            for scheme in ('para','page'):
                if not split and scheme=='page':continue
                meta=[ed,int(split),scheme]
                data0=list(records(ls,scheme))
                for h,j,body,v in data0:
                    if not (v[0,0]+v[0,3]+v[0,5]+v[0,8]):continue
                    hits.append([*meta,h.quire,h.sheet,h.hand,h.id,int(h.quire not in PILOT),j+1,h.words[j],
                             ' '.join(x.id+'='+x.words[j] for x in body),*v[0,:]])
                for mode in ('inner','first'):
                    selected=[z for z in data0 if (z[1]>0)==(mode=='inner')]
                    for scope in (['confirm','all','pilot','noT','hand1','hand2','hand3','hand4','hand5'] if split and scheme=='para' else ['confirm','all']):
                        d=section(selected,scope)
                        if not d:continue
                        uq=sorted(set(h.quire for h,j,ls,v in d))
                        byq=np.array([np.sum([z[3] for z in d if z[0].quire==q],axis=0) for q in uq])
                        z=byq.sum(axis=0)
                        key=[*meta,mode,scope,len(uq),len({x[0].id for x in d}),len(d)]
                        for j,after in enumerate(groups):
                            t=z[j]
                            stats.append([*key,after,*t,t[0]+t[3]-t[5]-t[8],t[0]+t[2]-t[5]-t[7]])
                            if scope=='all':
                                for q,v in zip(uq,byq[:,j,:]):qs.append([*meta,mode,q,after,*v])
                            if scope in ('confirm','all','noT') and after in ('ch','five','any'):
                                for added,k in [(1,3),(0,2)]:
                                    # Give every lower pf to the abbreviation model, no deduction for k(e) to retain upstairs.
                                    a=byq[:,j,0];b=byq[:,j,5]+byq[:,j,k+5]
                                    vals=bound(a,b)
                                    test.append([*key,after,added,a.sum(),b.sum(),*vals])
                                    if scope=='confirm' and mode=='inner' and split and after=='ch':
                                        print(*key,after,added,'A %.1f B %.2f ratio %.4f hi %.4f p %.6f (%i,%i)'%(a.sum(),b.sum(),*vals[:5]))
    info='edition split scheme'
    tags=info+' position scope quires tops n'
    fields=' '.join(k+'_'+x for k in ('top','body') for x in codes)
    tbl('pools',tags+' right '+fields+' delta_e delta_bare',stats)
    tbl('supply',tags+' right e top_pf capacity ratio high99 p_flip plus minus absent',test)
    tbl('quires',info+' position quire right '+fields,qs)
    tbl('ch_cases',info+' quire sheet hand locus held position word comparison '+fields,hits)
if __name__=='__main__':run()
