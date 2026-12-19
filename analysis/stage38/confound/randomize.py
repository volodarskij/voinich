"""Conditional randomization of complete words or line fragments. Uses no new images."""
import os,sys
from pathlib import Path
C=Path(__file__).resolve().parent
sys.path.insert(0,str(C.parent))
sys.dont_write_bytecode=True
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from collections import defaultdict, Counter
import theme as tm

words4=('dain','dal','s','dam')
n=len(tm.ids)
qi=np.unique(tm.qs,return_inverse=True)[1]
gaps=('<->','<~>')

def slots(join):
    pages={p:i for i,p in enumerate(tm.ids)}
    out=[]
    for r in tm.read('ZL',join):
        if r.p not in pages or not r.kind.startswith('P'): continue
        i=pages[r.p]
        cuts=['L']+r.cuts+['R']
        breaks=[k for k,c in enumerate(cuts) if c in gaps+('L','R')]
        for a,b in zip(breaks,breaks[1:]):
            for k in range(a,b):
                w=r.words[k]
                left,right=cuts[k:k+2]
                out.append(dict(i=i,p=r.p,name=r.name,k=k+1,word=w,seg=(r.name,a),length=b-a,
                  group=(tm.sheets[i],r.lang,r.hand),left=left,right=right,
                  st=left=='L',en=right=='R',after=left in gaps,before=right in gaps,
                  types=(cuts[a],cuts[b]),ambig=',' in (left,right),paragraph=(r.start,r.end)))
    return out

def part(rows,mode):
    groups=defaultdict(list)
    if mode=='segments':
        segments=defaultdict(list)
        for k,r in enumerate(rows):
            segments[r['seg']].append(k)
        for ii in segments.values():
            r=rows[ii[0]]
            key=(r['group'],r['types'],len(ii),tuple(k for k,t in enumerate(ii) if not rows[t]['word']))
            groups[key].append(ii)
    else:
        for i,r in enumerate(rows):
            if not r['word']:continue
            length=len(r['word'])
            key=(r['group'],r['st'],r['en'],r['after'],r['before'],r['ambig'],min(5,3 if length==4 else length))
            if mode=='strict':
                key+=(length,r['paragraph'],r['length']<=3)
            groups[key].append([i])
    # Randomly permute the original destinations of equal-sized packets.
    src=np.array([r['i'] for r in rows])
    grouped=defaultdict(list)
    possible=np.zeros(len(rows),bool)
    expected=np.zeros(len(rows),float)
    for packets in groups.values():
        idx=np.array(packets)
        ps=src[idx[:,0]]
        if np.unique(ps).size<2:continue
        possible[idx]=True
        counts=np.bincount(ps)
        expected[idx]=(1-counts[ps]/len(ps))[:,None]
        grouped[len(packets),idx.shape[1]].append(idx)
    return {k:np.array(a)for k,a in grouped.items()},possible,expected

def random_pages(src,groups,rng,b):
    ps=np.tile(src,(b,1))
    for (m,L),ind in groups.items():
        dest=src[ind[:,:,0]]
        order=rng.permuted(np.broadcast_to(dest,(b,)+dest.shape),axis=2)
        ps[:,ind]=order[:,:,:,None]
    return ps

def evaluate(source,rows,labels):
    # A word never moves between quires or sheets. Precompute compact
    # indices for (sheet,word), (quire,word), and the word itself.
    keep=np.array([bool(r['word'])for r in rows])
    ws=np.array([r['word']for r in rows])[keep]
    word,wid=np.unique(ws,return_inverse=True)
    NW=len(word)
    s=source[keep]
    sheet=np.unique(tm.sheets,return_inverse=True)[1]
    sq=np.unique(sheet[s]*NW+wid,return_inverse=True)[1]
    qw=np.unique(qi[s]*NW+wid,return_inverse=True)[1]
    col=np.array([list(np.flatnonzero(sheet==k)).index(i) for i,k in enumerate(sheet)])
    trial=[tm.Trial(y,'sheet',1) for y in labels]
    coeff=np.vstack([t.train for t in trial])
    def score(pages):
        p=pages[:,keep]
        b,t=p.shape
        # Mark one occurrence per (word,page) by overwriting duplicates.
        lut=np.zeros((b,4*(sq.max()+1)),dtype=int)
        local=sq*4+col[p]
        ix=np.arange(b)[:,None]
        positions=np.arange(t)
        lut[ix,local]=positions
        unique=lut[ix,local]==positions
        pc=p+n*ix
        def hist(ind,weights,L):
            return np.bincount(ind.ravel(),weights.ravel(),minlength=L)
        norm=1/np.sqrt(np.maximum(1,hist(pc,unique,b*n)))
        scale=unique*norm[pc]
        out=[]
        for t,c in zip(trial,coeff):
            # Per fold, coefficient of each word = total minus held-out quire.
            weight=c[p]*scale
            def accumulate(ids):
                stride=ids.max()+1
                keys=ids+ix*stride
                return hist(keys,weight,b*stride)[keys]
            v=hist(pc,scale*(accumulate(wid)-accumulate(qw)),n*b).reshape(b,n)
            diff=v[:,t.i]-v[:,t.j]
            out.append(.5+.5*(np.sign(np.where(abs(diff)<1.e-10,0,diff))*t.goal[0])@t.w)
        return np.array(out).T
    return score

def summarize(v,**attrs):
    high=int(np.sum(v>=v[0]-1.e-10))
    return dict(**attrs,score=round(v[0],6),null=round(v[1:].mean(),6),q95=round(np.quantile(v[1:],.95),6),
                upper=high,total=len(v),p=round(high/len(v),7))

def main():
    report=[];positions=[];movable=[];spot=[]
    for join in (False,True):
        book='join' if join else 'ZL'
        rows=slots(join)
        y=[tm.labels('heads',j)for j in range(2)]
        source=np.array([r['i']for r in rows])
        score=evaluate(source,rows,y)
        true=score(source[None,:])[0]
        M=tm.matrix(tm.sets('ZL',join))
        for j in (0,1):
            assert abs(tm.Trial(y[j],'sheet',1).test(M)[0]['score']-true[j])<1.e-6
        for word in ('ALL',)+words4:
            rr=[r for r in rows if r['word'] and word in ('ALL',r['word'])]
            interior=sum(not any(r[k]for k in ('st','en','before','after')) for r in rr)
            positions.append(dict(book=book,word=word,n=len(rr),pages=len(set(r['i']for r in rr)),interior=interior,
                              **{k:sum(r[k]for r in rr) for k in ('st','en','before','after','ambig')}))
        for r in rows:
            if r['word'] in words4:
                spot.append(dict(book=book,**{k:r[k]for k in ('name','k','word','left','right','length')},heads=y[0][r['i']]))
        for mode in ('slots','segments','strict'):
            rng=np.random.default_rng(383097)
            groups,possible,expected=part(rows,mode)
            for word in ('ALL',)+words4:
                ii=np.array([bool(r['word'])and word in ('ALL',r['word'])for r in rows])
                movable.append(dict(book=book,mode=mode,word=word,n=ii.sum(),can_move=possible[ii].sum(),
                    mean_moved=round(expected[ii].sum(),2),share=round(expected[ii].mean(),5)))
            vals=[true[None,:]]
            for _ in range(100):
                vals.append(score(random_pages(source,groups,rng,50)))
            v=np.vstack(vals)
            for j in range(2):
                result=summarize(v[:,j],book=book,mode=mode,judge=j)
                report.append(result);print(result,flush=True)
    for name,data in [('slots',report),('positions',positions),('movable',movable),('locations',spot)]:
        tm.write(C/(name+'.tsv'),data)
if __name__=='__main__':main()
