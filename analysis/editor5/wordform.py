"""Whole-word sensitivity analysis on literal readings. No OCR and no manual reboxing."""
from leaf_data import distinct
from opening import prepare
from shapes import *
VOC=('daiin','cheody','sheody','chedy')
TARGET='f65v'
WORD_MEASURES=('grid','turn','ratio','glyphs')
def retrieve():
    cohort=sorted(set(r['p']for r in read(OUT/'neighbor_pages.tsv')))
    search={w[3]for w in fol(TARGET)['words']if len(w[3])>=3 and '?'not in w[3]}
    by=defaultdict(list);support=defaultdict(set)
    for p in cohort:
        f=fol(p)
        for k,w in enumerate(f['words']):
            if w[3] not in search or f['lines'][w[1]][1]!='P':continue
            if f['bifolio']!='H2' and w[2]:support[w[3]].add(f['hand'])
            by[p].append((k,w[3]))
    allh={s for s,h in support.items()if h.issuperset('1235')}
    comparable=[p for p in cohort if set(VOC)<={s for k,s in by[p]}]
    shared=set.intersection(*[{s for k,s in by[p]} for p in ('f65v','f66r','f66v','f57r')])
    assert shared==set(VOC)
    return [(p,[(k,int(s in allh),int(s in VOC and p in comparable))for k,s in by[p] if s in allh or (s in VOC and p in comparable)]) for p in cohort if by[p]]
def measure_words(task):
    p,go=task
    f=fol(p);z=cv.imread(str(scan(p)),1)[:,:,1].copy()
    out=[]
    for i,wide,main in go:
        w=f['words'][i];b=w[2]
        t=dict(p=p,hand=f['hand'],sheet=f['bifolio'],word=w[0],eva=w[3],widx=i,box=boxstr(b),wide=wide,main=main,level='/'.join(w[7]))
        data=None
        if b:
            x,y,X,Y=b;a=z[y:Y,x:X];v=contrast(a)
            if v is not None and min(a.shape)>=9 and v[1]>=18:
                hi,wd=a.shape
                m=cv.GaussianBlur(a,(3,3),.65)<v[2]-.42*v[1]
                curve=distinct(a)
                if m.sum()>=45 and curve is not None:
                    yy,xx=np.nonzero(m)
                    grid=np.bincount((yy*6//hi)*16+(xx*16//wd),minlength=96)
                    data=np.r_[np.sqrt(grid/grid.sum()),curve[:78],np.log(wd/hi)]
        out.append((dict(**t,good=int(data is not None)),np.zeros(175)if data is None else data))
    return out
def build():
    tasks=retrieve()
    with Pool(4) as pool:
        out=[s for a in pool.map(measure_words,tasks) for s in a]
    write(OUT/'word_boxes.tsv',[t for t,x in out])
    np.savez_compressed(IN/'wordform.npz',f=np.stack([x for t,x in out]).astype('float32'))
    print('forms',len(out),sum(t['good']for t,x in out),'main',sum(t['main']for t,x in out))
def score():
    data=read(OUT/'word_boxes.tsv');X=np.load(IN/'wordform.npz')['f'].astype(float)
    whole=defaultdict(list);first={}
    for i,t in enumerate(data):
        if t['good']=='1':whole[t['eva']].append(i)
        if t['main']=='1':first.setdefault((t['p'],t['eva']),i)
    pages13=sorted({p for p,v in first})
    assert len(pages13)==13 and len(first)==52
    targets={v:j[0]for v,ix in whole.items() if(j:=[i for i in ix if data[i]['p']==TARGET])}
    _,Z=prepare();S=read(OUT/'leaf_index.tsv')
    gBy=defaultdict(lambda:defaultdict(list))
    for r in S:gBy[r['word']][r['g']].append(int(r['index']))
    def gd(a,b):
        A=gBy[a];B=gBy[b]
        common=sorted(set(A)&set(B))
        return float(np.mean([((Z[A[g]].mean(0)-Z[B[g]].mean(0))**2).sum() for g in common])) if common else np.nan
    rows=[]
    for vocab,ids in whole.items():
        if vocab not in targets:continue
        origin=targets[vocab];w=data[origin]['word']
        for j in ids:
            r=data[j]
            if r['sheet']=='H2':continue
            D=(X[j]-X[origin])**2
            g=gd(w,r['word'])
            rows.append(dict(target=w,word=r['word'],eva=vocab,p=r['p'],hand=r['hand'],sheet=r['sheet'],main=int(r['main']),wide=int(r['wide']),
                             first=int(first.get((r['p'],vocab))==j),grid=round(D[:96].sum(),7),turn=round(D[96:174].sum(),7),ratio=round(D[-1],7),glyphs=round(g,7)if np.isfinite(g) else ''))
    write(OUT/'word_distances.tsv',rows)
    rank=[];individual=[];broad=[]
    for mode in WORD_MEASURES:
        for first_only in (1,0):
            samples=[r for r in rows if r['main'] and (not first_only or r['first']) and r[mode]!='']
            pBy=defaultdict(list)
            for v in VOC:
                eligible=[r for r in samples if r['eva']==v]
                score0={p:np.mean([r[mode]for r in eligible if r['p']==p])for p in pages13 if any(r['p']==p for r in eligible)}
                norm=np.mean(list(score0.values()))
                for n,(p,s) in enumerate(sorted(score0.items(),key=lambda x:x[1]),1):
                    pBy[p].append(s/norm)
                    individual.append(dict(mode=mode,first=first_only,eva=v,rank=n,p=p,h=fol(p)['hand'],sheet=fol(p)['bifolio'],distance=round(s,6),norm=round(s/norm,6)))
            agg=sorted([(float(np.mean(z)),p)for p,z in pBy.items()if len(z)==4])
            for n,(s,p) in enumerate(agg,1):
                rank.append(dict(mode=mode,first=first_only,rank=n,p=p,h=fol(p)['hand'],sheet=fol(p)['bifolio'],distance=round(s,6),n_pages=len(agg)))
        words=sorted({r['eva']for r in rows if r['wide']})
        for v in words:
            eligible=[r for r in rows if r['wide'] and r['eva']==v and r[mode]!='']
            byblock=defaultdict(list)
            for r in eligible:byblock[r['hand'],r['sheet']].append(r[mode])
            b={h:[np.mean(q)for(a,k),q in byblock.items()if a==h]for h in '1235'}
            if min(map(len,b.values()))==0:continue
            score0={h:np.mean(z)for h,z in b.items()}
            broad.append(dict(mode=mode,eva=v,closest=min(score0,key=score0.get),before3=int(score0['5']<score0['3']),n=len(eligible),**{'s'+h:len(b[h])for h in '1235'},**{'d'+h:round(float(score0[h]),6)for h in '1235'}))
    write(OUT/'word_pages.tsv',rank);write(OUT/'word_single.tsv',individual);write(OUT/'word_more.tsv',broad)
    return data,first
if __name__=='__main__':build();score()
