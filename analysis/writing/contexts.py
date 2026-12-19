"""Exploratory controls for context and box geometry, using the strict transfer set."""
from transfer import *
from itertools import groupby
from collections import Counter
def fixed_measurements(base):
    z=archive(base)
    scans={r['oid']:r for r in readtab('scans.tsv')}
    obs=[]
    for oid,group in groupby(readtab('strict_boxes.tsv'),lambda r:r['oid']):
        s=scans[oid]
        with Image.open(image_path(base,s)) as img:a=np.asarray(img.convert('L'))
        for r in group:
            page=r['word'].split('.')[0];data=json.loads(z.read('data/v1/folio/'+page+'.json')) if not obs or page!=obs[-1]['page'] else data
            seq=data['glyphs'];j=int(r['index']);w=seq[j][0];word=data['words'][w][3]
            i=j-(2 if r['glyph']=='iin' else 0)
            left=seq[i-1][1] if i>0 and seq[i-1][0]==w else '#'
            right=seq[j+1][1] if j+1<len(seq) and seq[j+1][0]==w else '#'
            context=left+r['glyph']+right
            typ='+'.join(seq[j][5])
            x,y,bw,bh=[int(r[k]) for k in ('x','y','width','height')]
            ww,hh=(68,102) if r['glyph']=='k' else (116,76)
            cx=x+bw//2;cy=y+bh//2
            def sub(xc,yc):
                assert xc>=ww//2 and yc>=hh//2 and xc+ww//2<=a.shape[1] and yc+hh//2<=a.shape[0]
                return a[yc-hh//2:yc+hh//2,xc-ww//2:xc+ww//2]
            patch=sub(cx,cy)
            lo,hi=np.percentile(patch,(4,75))
            ink=(((hi-patch)/(hi-lo)).clip(0,1)-.25).clip(min=0)
            oy,ox=np.indices(ink.shape)
            dx=round(np.clip((ox*ink).sum()/ink.sum()-(ww-1)*.5,-8,8))
            dy=round(np.clip((oy*ink).sum()/ink.sum()-(hh-1)*.5,-8,8))
            raw=cellmeans(patch)[0]
            norm=cellmeans(sub(cx+dx,cy+dy))[0]
            obs.append(dict(annotation=r['annotation'],page=page,context=context,daiin=int(word=='daiin'),method=typ,dx=dx,dy=dy,
                        **{f'w{i}':f'{v:.8f}' for i,v in enumerate(raw)},**{f'm{i}':f'{v:.8f}' for i,v in enumerate(norm)}))
    write('context_windows.tsv',obs)
    z.close()
def score():
    meta=readtab('strict_counts.tsv'); keys=[q['sheet'] for q in meta]
    hand=np.array([int(q['hand']) for q in meta]); quires=np.array([int(q['quire']) for q in meta])
    groups=hand!=5
    y=hand[groups];qs=quires[groups]
    cases=[list(combinations(np.flatnonzero(qs==q),sum((qs==q)&(y==2)))) for q in (4,5,6,7)]
    perms=np.ones((288,len(y)),int)
    for i,choice in enumerate(product(*cases)):perms[i,list(sum(choice,()))]=2
    original,=np.flatnonzero((perms==y).all(1))
    factors=['auto','auto-checked','auto-placed','owner-traced']
    paired=list(zip(readtab('strict_cells.tsv'),readtab('context_windows.tsv'),strict=True))
    rows=[]; detail=[]
    for context in ['k','iin','oka','oke','aiin#','daiin']:
        for measure in ['original','fixed','centred','annotation']:
            forms=defaultdict(lambda:defaultdict(list))
            n=Counter()
            for r,b in paired:
                assert r['annotation']==b['annotation']
                if context not in (r['glyph'],b['context']) and not(context=='daiin' and r['glyph']=='iin' and b['daiin']=='1'):continue
                if measure=='annotation':
                    values=[int(t==b['method']) for t in factors]+[int(b['method'] not in factors)]
                else:
                    a,prefix={'original':(r,'b'),'fixed':(b,'w'),'centred':(b,'m')}[measure]
                    values=[float(a[prefix+str(i)]) for i in range(64)]
                forms[r['sheet']][r['panel']].append(values)
                n[int(r['hand'])]+=1
            good=[k for k in keys if k in forms]
            use=np.array([k in forms for k in keys])
            design=np.array([np.mean([np.mean(z,axis=0) for z in forms[k].values()],axis=0) for k in good])
            test=hand[use]!=5
            labels=perms[:,use[groups]]
            q=qs[use[groups]];X=design[test]
            predictions=np.zeros_like(labels)
            for f in np.unique(q):
                dist=[]
                for g in [1,2]:
                    w=(labels==g)&(q[None,:]!=f)
                    assert w.sum(1).min()>0
                    ctr=(w/w.sum(1,keepdims=True))@X
                    dist.append(((ctr[:,None,:]-X[None,q==f,:])**2).sum(axis=2))
                predictions[:,q==f]=np.where(dist[0]<dist[1],1,2)
            scores=np.zeros(len(perms))
            for g in [1,2]: scores+=.5*((predictions==g)&(labels==g)).sum(axis=1)/(labels==g).sum(axis=1)
            # Export the ranking only when both folds of hand 5 are represented.
            ranks=['','']
            if test.size-test.sum()==2:
                for idx,a,b in [(0,'41/48','57/66'),(1,'57/66','41/48')]:
                    d=np.linalg.norm(design-design[good.index(a)],axis=1)
                    ranks[idx]=int((d<d[good.index(b)]-1.e-12).sum()) if measure!='annotation' else ''
            correct=predictions[original]==labels[original]
            hit1=sum(correct&(labels[original]==1));hit2=sum(correct&(labels[original]==2))
            rows.append(dict(context=context,measurement=measure,glyphs_1=n[1],glyphs_2=n[2],glyphs_5=n[5],
                         folds=sum(test),n1=sum(labels[original]==1),n2=sum(labels[original]==2),hits=sum(correct),hit1=hit1,hit2=hit2,
                         balanced=f'{scores[original]:.6f}',perm_ge=sum(scores>=scores[original]-1.e-10),rank_from_41=ranks[0],rank_from_57=ranks[1]))
            for idx,k in enumerate(np.array(good)[test]):
                detail.append(dict(context=context,measurement=measure,sheet=k,n=sum(map(len,forms[k].values())),hand=labels[original,idx],pred=predictions[original,idx]))
    write('context_scores.tsv',rows); write('context_folds.tsv',detail)
    print(Counter(q[1]['method'] for q in paired))
if __name__=='__main__':
    if len(sys.argv)>1:fixed_measurements(Path(sys.argv[1]))
    score()
