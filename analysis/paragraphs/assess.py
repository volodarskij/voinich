"""Held-out scores, true vs reordered text, state agreement and calibration on known examples."""
from infer import *
import collections

def read(name):return load_table(OUT/(name+'.tsv'))
def save(name,rr):write(OUT/(name+'.tsv'),rr)
def total(rows,k):return sum(float(r[k]) for r in rows)
def select(rr,ed,scope):
    return [r for r in rr if r['ed']==ed and (scope=='all' or (r['q']=='T')==(scope=='T'))]
def resample(s,groups,seed):
    tbl=np.array([[total(rows,k) for k in ('words','gain','first_n','first_gain')] for rows in groups])
    draws=np.random.default_rng(seed).integers(0,len(tbl),size=(20000,len(tbl)))
    x=tbl[draws].sum(1)
    for pos,pref in [(0,''),(2,'first_')]:
        keep=x[:,pos]>0
        lo,hi=np.percentile(x[keep,pos+1]/x[keep,pos],[2.5,97.5])
        s.update({pref+'lo':lo,pref+'hi':hi})
def aggregate():
    rr=read('scores')
    states=read('states')
    by=[]
    summary=[]
    for ed in ('ZL','IT')+MODES:
        synth=ed in MODES
        allrows=select(rr,ed,'all')
        for q in sorted({r['q'] for r in allrows}):
            later=[r for r in allrows if r['q']==q and r['para']!='1']
            words=total(later,'words')
            by.append(dict(ed=ed,q=q,paras=len(later),words=int(words),gain=total(later,'gain'),
                           per_word=total(later,'gain')/words if words else '',
                           first=total(later,'first_gain')/total(later,'first_n') if words else ''))
        for scope in (['all'] if synth else ['all','noT','T']):
            rows=select(rr,ed,scope)
            ss=select(states,ed,scope)
            later=[r for r in rows if r['para']!='1']
            denom=total(later,'words')
            assert len(later)>0 and all(abs(float(r['gain']))<1e-8 for r in rows if r['para']=='1')
            unit='page' if synth or scope=='T' else 'q'
            groups=defaultdict(list)
            for r in later:groups[r[unit]].append(r)
            overall=total(rows,'words')
            rec=dict(ed=ed,scope=scope,paragraphs=len(rows),words=int(overall),later=len(later),
                     after_words=int(denom),gain=total(later,'gain')/denom,first_n=int(total(later,'first_n')),
                     first_gain=total(later,'first_gain')/total(later,'first_n'),units=len(groups),
                     unit=unit,wins=sum(total(g,'gain')>0 for g in groups.values()),
                     confidence=np.mean([float(r['confidence']) for r in ss]),
                     stable=sum(r['votes']=='3' for r in ss))
            resample(rec,list(groups.values()),51298)
            for k in ('base','chain','no_memory','iid','feedback'):
                rec[k]=total(rows,k)/overall if rows[0][k] else ''
            for k in ('gain2','gain6'):rec[k]=total(later,k)/denom if not synth else ''
            summary.append(rec)
    save('summary',summary)
    save('quires',by)
    truth=read('sim_labels')
    sims=[]
    for ed in MODES:
        g=[r for r in truth if r['ed']==ed]
        late=[r for r in g if r['para']!='1']
        sims.append(dict(ed=ed,paragraphs=len(g),later=len(late),
                    guessed=sum(r['prior']==r['truth'] for r in late) if ed!='plain' else '',
                    recovered=sum(r['after']==r['truth'] for r in g) if ed!='plain' else ''))
    save('simulation',sims)

def ari(a,b):
    # Adjusted Rand index is invariant to permutation of the state labels.
    m=np.bincount(a*4+b,minlength=16).reshape(4,4)
    comb=lambda v:float(np.sum(v*(v-1)/2))
    total=len(a)*(len(a)-1)/2
    x=comb(m.sum(1));y=comb(m.sum(0));e=x*y/total
    return (comb(m)-e)/(.5*(x+y)-e) if .5*(x+y)>e else 1.

def align():
    z,i=({(r['page'],r['para']):r for r in read('states') if r['ed']==ed} for ed in ('ZL','IT'))
    paired=[]
    perm={}
    for f in range(4):
        perm[f]=map_to(choose('ZL',f)['b'],choose('IT',f)['b'])
    for pair in load_table(D/'alignment/pairs.tsv'):
        if pair['strict']!='1':continue
        page=pair['page']
        a=z[page,pair['zl']];b=i[page,pair['it']]
        assert a['fold']==b['fold']
        x=int(a['label']);y=int(perm[int(a['fold'])][int(b['label'])-1])+1
        paired.append(dict(page=page,fold=a['fold'],q=a['q'],zl=pair['zl'],it=pair['it'],
                      z_label=x,i_original=b['label'],i_aligned=y,same=int(x==y),
                      z_conf=a['confidence'],i_conf=b['confidence'],z_votes=a['votes'],i_votes=b['votes']))
    assert len(paired)==660
    save('pairs',paired)
    groups=defaultdict(list)
    for r in paired:groups[r['page']].append(r)
    rng=np.random.default_rng(51584)
    boot=9999
    results=[]
    for name in ('all','multi','noT','T','0','1','2','3'):
        g=[rows for rows in groups.values() if name=='all' or (name=='multi' and len(rows)>1)
           or (name=='T' and rows[0]['q']=='T') or (name=='noT' and rows[0]['q']!='T') or name==rows[0]['fold']]
        null=np.zeros(boot)
        obs=0
        for rows in g:
            x=np.array([r['z_label'] for r in rows])-1
            y=np.array([r['i_aligned'] for r in rows])-1
            obs+=int((x==y).sum())
            null+=(y[rng.random((boot,len(x))).argsort(1)]==x).sum(1)
        rr=sum(g,[])
        ix=np.array([r['z_label'] for r in rr])-1
        iy=np.array([r['i_aligned'] for r in rr])-1
        results.append(dict(scope=name,pages=len(g),n=len(rr),matches=obs,rate=obs/len(rr),
                            expected=null.mean()/len(rr),p=(1+sum(null>=obs))/(1+boot),
                            mapping=''.join(str(k+1) for k in perm[int(name)]) if name.isdigit() else '',
                            ari=ari(ix,iy) if name.isdigit() else ''))
    save('agreement',results)
    book=[]
    for page in [p['id'] for p in pages('ZL')]:
        zrows=[r for r in z.values() if r['page']==page]
        irows=[r for r in i.values() if r['page']==page]
        f=int(zrows[0]['fold'])
        cl=lambda r:str(1+perm[f][int(r['label'])-1])
        paired_here=groups[page]
        book.append(dict(page=page,fold=f,q=zrows[0]['q'],lang=zrows[0]['lang'],
                        ZL=' '.join(r['label'] for r in zrows),IT_aligned=' '.join(map(cl,irows)),
                        paired=len(paired_here),matches=sum(r['same'] for r in paired_here)))
    save('sequences',book)

def order():
    # Keep paragraph 1 fixed. Joint likelihood for each randomly reordered page.
    # The base and independent normalization terms cancel when the content is permuted.
    rng=np.random.default_rng(779)
    boot=9999
    summ=[];details=[]
    for ed in ('ZL','IT')+MODES:
        groups=defaultdict(list)
        for r in read('states'):
            if r['ed']==ed:groups[r['page']].append(r)
        differences={}
        models={f:choose(ed,f) for f in set(int(g[0]['fold']) for g in groups.values())}
        quire={}
        for page,g in groups.items():
            n=len(g)
            if n<3:continue
            quire[page]=g[0]['q']
            m=models[int(g[0]['fold'])]
            ini=m['ini'][{'A':0,'B':1,'-':2}[g[0]['lang']]]
            emit=np.array([[float(r['emit'+str(s)]) for s in range(1,5)] for r in g])
            ll=np.exp(emit-emit.max(1,keepdims=True))
            post=ll[0]*ini
            post=np.tile(post/post.sum(),(boot+1,1))
            orders=np.vstack([np.arange(n-1),rng.random((boot,n-1)).argsort(1)])+1
            vals=np.zeros(boot+1)
            for o in orders.T:
                z=(post@m['T'])*ll[o]
                mass=z.sum(1)
                vals+=np.log2(mass)
                post=z/mass[:,None]
            d=vals[0]-vals[1:]
            differences[page]=d
            details.append(dict(ed=ed,page=page,q=quire[page],n=n,advantage_bits=d.mean()))
        for scope in (['all'] if ed in MODES else ['all','noT','T']):
            keys=[p for p in differences if scope=='all' or (quire[p]=='T')==(scope=='T')]
            v=sum(differences[p] for p in keys)
            n=sum(len(groups[p])-1 for p in keys)
            summ.append(dict(ed=ed,scope=scope,pages=len(keys),later=n,advantage_bits=v.mean(),
                             per_later=v.mean()/n,null_sd=v.std(),p=(1+(v<=1e-9).sum())/(1+boot)))
    save('order',summ)
    save('order_pages',details)
if __name__=='__main__':aggregate();align();order()
