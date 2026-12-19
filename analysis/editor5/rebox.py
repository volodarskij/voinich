"""Coordinates are tested systematically around a reviewed margin, never chosen by score."""
from parts import *
from classify import train
from itertools import product
def get_boxes():
    data=read(OUT/'glyphs.tsv')
    todo=[r for r in data if r['word'] in KEY and r['g']=='k' or r['case'] in ('23','39','31','42')]
    output=[];values=[]
    for r in todo:
        p=r['p'];a=cv.imread(str(scan(p)),1)[:,:,1].copy()
        b=cv.GaussianBlur(a,(3,3),.65)
        base=KEY.get(r['word'],ibox(r['box']))
        for margins in [(0,0,0,0),*product((-2,0,2),repeat=4)]:
            if margins==(0,0,0,0) and output and output[-1]['word']==r['word']:continue
            bb=[x+d for x,d in zip(base,margins)]
            res=measure(a,b,bb,r['g'])
            if res is None:continue
            ink,f=res
            output.append(dict(word=r['word'],p=p,h=r['hand'],sheet=r['sheet'],case=r['case'] or 'dark',g=r['g'],box=boxstr(bb),default=int(not any(margins)),contrast=int(round(ink[0]*255))))
            values.append(f)
    write(OUT/'boxes.tsv',output)
    np.savez_compressed(IN/'boxes.npz',f=np.stack(values))
def summarize():
    rows=read(OUT/'glyphs.tsv');raw=np.load(IN/'measures.npz')['f']
    boxes=read(OUT/'boxes.tsv');B=np.load(IN/'boxes.npz')['f']
    clean={int(r['index']) for r in read(OUT/'parts.tsv') if r['clean']=='1'}
    records=[];scores=[]
    for w in sorted(set(r['word'] for r in boxes)):
        ix=np.array([i for i,r in enumerate(boxes) if r['word']==w])
        b=boxes[ix[0]]
        h=b['h'];g=b['g']
        if h=='5':continue
        pos=np.array([i for i,r in enumerate(rows) if r['eligible']=='1' and r['word']!=w and r['g']==g and r['hand'] in (h,'5')])
        lookup=lambda k:np.array([rows[i][k]for i in pos])
        hand=lookup('hand');sheet=lookup('sheet');pre=lookup('pre');post=lookup('post');eva=lookup('eva')
        mask={'all':np.ones_like(hand,bool)}
        if g=='s':
            mask.update(initial=pre=='#',final=(post=='#')&(pre!='#'),inside=(pre!='#')&(post!='#'))
        if g=='n':mask.update(iin=np.char.endswith(eva,'iin'),daiin=eva=='daiin')
        if g=='k':mask.update(clean=np.isin(pos,list(clean)),flanks=(pre=='o')&(post=='e'))
        for cond,subset in mask.items():
            for o,other in [('F1','H1'),('H1','F1')]:
                for j,mode in enumerate(MODES):
                    if cond!='all' and j:continue
                    Z=raw[pos,j].astype(float)
                    ok=subset&np.isfinite(Z).all(1)
                    a=np.flatnonzero(ok&(hand=='5')&(sheet==o)); d=np.flatnonzero(ok&(hand=='5')&(sheet==other))
                    t=np.flatnonzero(ok&(hand==h)&(sheet!=b['sheet'])&(sheet!='H1'))
                    c=np.flatnonzero(ok&(hand==h)&(sheet==b['sheet']))
                    if min(map(len,[a,d]))<3 or len(t)<6 or len(c)<3:continue
                    nxt=np.flatnonzero(np.isfinite(B[ix,j]).all(1))
                    if not len(nxt):continue
                    v=train(np.vstack((Z,B[ix[nxt],j])),a,t,np.r_[sheet,np.repeat('xx',len(nxt))])
                    refs=v[c];q=v[d];subjects=v[-len(nxt):]
                    pref=topq(subjects,refs);pfive=topq(subjects,q)
                    k=np.flatnonzero(nxt==0)[0] if 0 in nxt else None
                    records.append(dict(word=w,h=h,g=g,origin=o,mode=mode,cond=cond,n_train5=len(a),n_ctrl=len(c),n5=len(q),
                        auc=round(auc(q,refs),5),ge_ctrl=int((refs>=subjects[k]).sum())if k is not None else '',ge5=int((q>=subjects[k]).sum())if k is not None else '',
                        p=round(float(pref[k]),6) if k is not None else '',nboxes=len(nxt),lo=round(float(min(pref)),6),hi=round(float(max(pref)),6),
                        nbest=sum(pref<=.01),nnear=sum(pref<=.05),m5=round(float(np.median(pfive)),6)))
                    if mode=='base' and cond=='all':
                        for jj,pr,p5 in zip(ix[nxt],pref,pfive):scores.append(dict(word=w,box=boxes[jj]['box'],origin=o,p=round(pr,7),p5=round(p5,7)))
    write(OUT/'rebox.tsv',records)
    write(OUT/'rebox_ranks.tsv',scores)
if __name__=='__main__':get_boxes();summarize()
