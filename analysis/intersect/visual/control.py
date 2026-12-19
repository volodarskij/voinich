"""Matched comparisons, plus nested selection of a picture-linked string family."""
from collections import defaultdict, Counter
from itertools import product
from merge import info, save, corpus, single_labels
from transfer import prose
from scan_groups import feats, filter_families
from follow import metadata
import numpy as np

def match_rule(w,f,cond):
    if cond=='len':return (len(w),)
    chars=('l' if f=='l$' else 'od')
    if not all(c in w for c in chars):return None
    if cond=='contains':return (len(w),)
    if cond=='counts':return (len(w),)+tuple(w.count(c) for c in chars)
    return (len(w),w[0])+tuple(w.count(c) for c in chars)

def matched(sample,f,cond):
    cells=defaultdict(Counter)
    for sec,ws in sample.items():
        for w in ws:
            key=match_rule(w,f,cond)
            if key is not None:cells[key][sec,int(f in feats(w))]+=1
    nB=nH=xB=xH=a=b=weight=0
    used=0
    for key,c in cells.items():
        nb=c['B',0]+c['B',1]; nh=c['H',0]+c['H',1]
        if nb*nh==0:continue
        used+=1
        xb=c['B',1]; xh=c['H',1]
        w=nb*nh/(nb+nh)
        weight+=w;a+=w*xb/nb;b+=w*xh/nh
        nB+=nb;nH+=nh;xB+=xb;xH+=xh
    return (used,xB,nB,xH,nH,round(a/weight,7),round(b/weight,7),round(b/a,6) if a>0 else '')

def nested(mode,by_page,labels):
    key={p:(metadata(p)[0],info(p)['bifolio']) for p in by_page}
    sheet=defaultdict(Counter);lens=Counter()
    for p,ws in by_page.items():
        sheet[key[p]].update(f for w in ws for f in feats(w))
        lens[key[p]]+=len(ws)
    folds=[];preds=[]
    b=[r for r in sorted(sheet) if r[0]=='B']
    h=[r for r in sorted(sheet) if r[0]=='H']
    for group1,group2 in product(b,h):
        excluded={group1[1],group2[1]}
        candidates=filter_families([r for r in labels if info(r[0])['bifolio'] not in excluded])
        def rates(group,f):
            return np.array([sheet[k][f]/lens[k] for k in group if k[1] not in excluded])
        scores=[]
        for direction,f,_ in candidates:
            a,d=rates(b,f),rates(h,f)
            sd=np.std(np.r_[a,d])
            if sd<1e-12:continue
            val=(a.mean()-d.mean())/sd*(1 if direction=='B' else -1)
            scores.append((-round(val,11),f,direction,(a.mean()+d.mean())/2))
        _,f,direction,threshold=min(scores)
        win=0;total=0
        for p,ws in by_page.items():
            sec,sh=key[p]
            if sh not in excluded:continue
            y=sum(f in feats(w) for w in ws)/len(ws)
            out=direction if y>threshold else ('H' if direction=='B' else 'B')
            win+=int(out==sec);total+=1
            preds.append((mode,group1[1],group2[1],f,direction,p,sec,round(y,7),round(threshold,7),out,int(out==sec)))
        folds.append((mode,group1[1],group2[1],len(candidates),f,direction,round(threshold,7),win,total))
    return folds,preds

def run():
    labels=list(single_labels(1,''))
    pairs=[];folds=[];pred=[];major=[];stats=[]
    for mode in ('ZL','IT','ZL+'):
        by_page={p:ws for p,ws in prose(mode).items() if metadata(p) in [('B','2','B'),('H','2','B')]}
        words=defaultdict(list)
        for p,ws in by_page.items():words[metadata(p)[0]].extend(ws)
        captions=defaultdict(list)
        for p,k,t,w in labels:
            if t in ('Ln','Lt','Lc','Lf'):captions['B' if t in ('Ln','Lt') else 'H'].append(w)
        for name,sample in [('P',words),('L',captions)]:
            if name=='L' and mode!='ZL':continue
            for f,cond in product(['~od','ody$','od$','l$'],['len','contains','counts','counts_first']):
                pairs.append((mode,name,f,cond,*matched(sample,f,cond)))
        x,y=nested(mode,by_page,labels)
        folds.extend(x);pred.extend(y)
        for p,ws in by_page.items():
            rows=[r for r in y if r[5]==p]
            assert len(rows)==5
            right=sum(r[-1] for r in rows)
            major.append((mode,p,metadata(p)[0],info(p)['bifolio'],right,int(right>=3),','.join(r[3] for r in rows)))
        for s in ('B','H','all'):
            rows=[r for r in major if r[0]==mode and (s=='all' or r[2]==s)]
            stats.append((mode,s,sum(r[4] for r in rows),5*len(rows),sum(r[5] for r in rows),len(rows)))
    save('controls.tsv','mode source family control strata xB nB xH nH matched_B matched_H ratio_H_B',pairs)
    save('nested.tsv','mode held_B held_H candidates selected direction cutoff correct total',folds)
    save('decisions.tsv','mode held_B held_H selected direction page known rate cutoff prediction correct',pred)
    save('votes.tsv','mode page section sheet votes_correct correct selected',major)
    save('performance.tsv','mode section raw_correct raw_decisions voted_correct pages',stats)

if __name__=='__main__':run()
