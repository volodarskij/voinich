"""Page geometry, within-sheet comparisons and residualization by training quire."""
import sys
sys.dont_write_bytecode=True
from randomize import C,np,tm,slots,words4,n,qi,gaps,summarize,defaultdict,Counter
from itertools import combinations

def page(i):
    p=tm.ids[i]
    rows=tm.raw[p]
    f=tm.fol(p)
    boxes={l[0]:l[3] for l in f['lines'] if l[1]=='P'}
    x,y,u,v=np.array([boxes[r.name]for r in rows]).T/np.array([f['width'],f['height']]*2)[:,None]
    width=u-x
    length=np.array([len(r.words)for r in rows])
    lengths=np.array([len(w)for r in rows for w in r.words if w])
    size=dict(lines=len(rows),paragraphs=sum(r.start for r in rows),words=length.sum(),characters=lengths.sum(),
        mean_length=lengths.mean(),sd_length=lengths.std(),singleton=(lengths==1).mean(),
        line_avg=length.mean(),line_sd=length.std(),line_max=length.max(),line_short=(length<=3).mean())
    geom=dict(left=x.min(),right=u.max(),top=y.min(),bottom=v.max(),y_mean=y.mean(),
        y_sd=y.std(),x_mean=x.mean(),x_sd=x.std(),end_mean=u.mean(),end_sd=u.std(),
        width=width.mean(),width_sd=width.std(),width_total=width.sum(),height=(v-y).mean(),
        height_sd=(v-y).std(),y_step=np.diff(y).mean(),y_gap=np.diff(y).max(),y_step_sd=np.diff(y).std(),
        turn_left=np.abs(np.diff(x)).mean(),turn_right=np.abs(np.diff(u)).mean(),
        upper=(y<1/3).mean(),lower=(v>2/3).mean(),verso=int(p.endswith('v')))
    cuts=[];inbound=[];outbound=[];segments=[];broken=[];coord=[]
    for j,r in enumerate(rows):
        stops=[0]+[k+1 for k,c in enumerate(r.cuts)if c in gaps]+[len(r.words)]
        lens=np.diff(stops)
        segments.extend(lens)
        cuts.append(len(lens)-1)
        if len(lens)>1:
            inbound.extend(lens[:-1]);outbound.extend(lens[1:])
            broken.append(y[j]);coord.extend(np.array(stops[1:-1])/len(r.words))
    cuts=np.array(cuts)
    edge=dict(gaps=cuts.sum(),broken=(cuts>0).sum(),many=(cuts>1).sum(),break_rate=(cuts>0).mean(),
        break_top=sum(h<1/3 for h in broken),break_bottom=sum(h>2/3 for h in broken),
        break_at=np.mean(coord or [0]),seg_avg=np.mean(segments),seg_sd=np.std(segments),
        seg_single=segments.count(1),seg_short=sum(k<=2 for k in segments),
        before_avg=np.mean(inbound or [0]),after_avg=np.mean(outbound or [0]),
        before_single=inbound.count(1),after_single=outbound.count(1),
        before_short=sum(k<=2 for k in inbound),after_short=sum(k<=2 for k in outbound))
    missing=length.sum()-len(lengths)
    uncertainty=dict(missing=missing,missing_rate=missing/length.sum(),
        missing_rows=sum(''in r.words for r in rows),commas=sum(r.cuts.count(',')for r in rows),
        comma_rate=sum(r.cuts.count(',')for r in rows)/length.sum(),comma_rows=sum(','in r.cuts for r in rows),
        unboxed=1-f['grade_card']['boxed_share'])
    return dict(size=size,geometry=geom,edges=edge,gaps=uncertainty)

def normalize(X):
    z=X-X.mean(axis=0)
    return z/np.sqrt((z*z).sum()/len(z))

def kernels():
    pages=[page(i)for i in range(n)]
    tm.write(C/'pages.tsv',[dict(p=p,sheet=tm.sheets[i],**{k:x for block in pages[i].values() for k,x in block.items()})
                           for i,p in enumerate(tm.ids)])
    out={}
    for key in pages[0]:
        x=np.array([list(t[key].values())for t in pages])
        x=normalize(np.clip((x-x.mean(axis=0))/np.maximum(1.e-8,x.std(axis=0)),-4,4))
        out[key]=x@x.T
    out['layout']=np.mean(list(out.values()),axis=0)
    rows,values=tm.grp('all')
    ix=defaultdict(list)
    for i,r in enumerate(rows):ix[r['p'],r['g']].append(i)
    hand=[]
    for typ in ['hinge','grid','box','stroke']:
        z=tm.transform(values,typ)
        v=np.array([np.concatenate([z[ix[p,g]].mean(axis=0)for g in tm.symbols]) for p in tm.ids])
        a=normalize(v)
        hand.append(a@a.T)
    out['writer']=np.mean(hand,axis=0)
    out['joint']=(4*out['layout']+out['writer'])/5
    return out

def distance(K):return np.diag(K)[None,:]+np.diag(K)[:,None]-2*K

def matched(G,y):
    # Eligibility depends only on the presence of a valid annotation.
    groups=defaultdict(list)
    for i,sh in enumerate(tm.sheets):
        if y[i]>=0:groups[sh].append(i)
    d=distance(G)
    def choices(ii):
        if len(ii)<2:yield [];return
        if len(ii)%2:yield from choices(ii[1:])
        for j in range(1,len(ii)):
            for rest in choices(ii[1:j]+ii[j+1:]):
                yield [(ii[0],ii[j])]+rest
    out=[];unmatched=[]
    for sh,ii in groups.items():
        pairs=min(choices(ii),key=lambda pairs:sum(d[i,j]for i,j in pairs))
        out.extend(pairs)
        unmatched.extend([d[i,j]for i,j in combinations(ii,2)if(i,j)not in pairs])
    return out,np.mean(unmatched)

def paired(Ks,y,pairs,judge):
    rng=np.random.default_rng(383721)
    Y=np.tile(y,(20000,1))
    by=Counter(tm.sheets[i]for i,j in pairs if y[i]!=y[j])
    N=sum(by.values())
    arr=[(i,j,1/len(by)/by[tm.sheets[i]]) for i,j in pairs if y[i]!=y[j]]
    I,J,W=map(np.array,zip(*arr))
    for i,j in pairs:
        Y[1:,[i,j]]=rng.permuted(Y[1:,[i,j]],axis=1)
    train=np.zeros_like(Y,float)
    for sh in set(tm.sheets):
        ix=[i for i in range(n)if tm.sheets[i]==sh and y[i]>=0]
        if ix:train[:,ix]=(Y[:,ix]-Y[:,ix].mean(axis=1,keepdims=True))/len(ix)
    out=[]
    for name,M in Ks.items():
        if name not in ('ZL','join','layout','writer','joint'):continue
        pred=train@(M*(qi[:,None]!=qi[None,:]))
        z=(pred[:,I]-pred[:,J])*(Y[:,I]-Y[:,J])
        score=.5+.5*np.sign(np.where(abs(z)<1.e-10,0,z))@W
        out.append(summarize(score,judge=judge,method=name,n=len(by),pairs=N))
    return out

def regress(K,y,words):
    # D^2 implements the per-sheet centering and the 1/n_s weights.
    D=np.zeros_like(K)
    for sh in set(tm.sheets):
        ii=[i for i in range(n)if tm.sheets[i]==sh and y[i]>=0]
        m=len(ii)
        if m>1:D[np.ix_(ii,ii)]=(np.eye(m)-1/m)/np.sqrt(m)
    for a in (.1,1,10):
        ridge=np.zeros_like(K)
        residual={tag:np.zeros_like(K)for tag in words}
        for q in np.unique(qi):
            test=qi==q
            U=D.copy();U[test]=0
            R=np.eye(n)-K@U@np.linalg.solve(U@K@U+a*np.eye(n),U)
            # Apply train weights y D^2 to K R^T / a for ridge predictions.
            ridge[:,test]=(K@R.T)[:,test]/a
            for tag,M in words.items():residual[tag][:,test]=(R@M@R.T)[:,test]
        yield f'ridge_{a}',ridge
        for tag,M in residual.items():yield f'{tag}_resid_{a}',M

def subwords(join):
    data=slots(join)
    for name in ('inner','edge','plain','plain_inner','inner_no4'):
        words=[set()for _ in range(n)]
        for r in data:
            if not r['word']:continue
            inner=not any(r[k]for k in ('st','en','before','after'))
            if name=='edge' and inner:continue
            if 'inner'in name and not inner:continue
            if 'plain'in name and any(c in gaps for c in r['types']):continue
            if 'no4'in name and r['word']in words4:continue
            words[r['i']].add(r['word'])
        yield name,tm.matrix(words)

def main():
    Ks=kernels()
    words={tag:tm.matrix(tm.sets('ZL',j)) for tag,j in [('ZL',False),('join',True)]}
    Ks.update(words)
    for tag in words:
        for name,M in subwords(tag=='join'):Ks[tag+'_'+name]=M
    out=[];matched_out=[];detail=[]
    for judge in (0,1):
        y=tm.labels('heads',judge)
        compare=tm.Trial(y,'sheet',20000)
        preds={}
        for name,M in list(Ks.items())+list(regress(Ks['joint'],y,words)):
            r,v=compare.test(M,judge=judge,method=name)
            out.append(r);preds[name]=v
        pairs,d2=matched(Ks['joint'],y)
        matched_out.extend(paired(Ks,y,pairs,judge))
        d=distance(Ks['joint'])
        for i,j in pairs:
            if y[i]>y[j]:i,j=j,i
            entry=dict(judge=judge,sh=tm.sheets[i],a=tm.ids[i],b=tm.ids[j],y_a=y[i],y_b=y[j],
                d2=round(d[i,j],5),other_d2=round(d2,5))
            for name in ('ZL','join','layout','writer','joint','ZL_resid_1','ZL_inner'):
                entry[name+'_delta']=round(preds[name][j]-preds[name][i],7)
            for k,letter in [(i,'a'),(j,'b')]:
                present={w for r in tm.raw[tm.ids[k]] for w in r.words}
                entry['words_'+letter]=' '.join(w for w in words4 if w in present)
            detail.append(entry)
    tm.write(C/'scores.tsv',out)
    tm.write(C/'matched.tsv',matched_out)
    tm.write(C/'pairs.tsv',detail)

if __name__=='__main__':main()
