"""Page-level scoring without fitting on evaluation targets."""
from model import *
from page_hist import profile_score
from collections import Counter, defaultdict
import functools

def ngram_scores(train, docs):
    out={f'markov_{k}':[] for k in [2,4,8]}
    for style in 'AB':
        stats=defaultdict(Counter)
        for row in words([d for d in train if d['lang']==style]):
            for w in row:
                for i,c in enumerate(w+'.'):
                    ctx='.'+w[:i]
                    for k in range(min(len(ctx),8)+1):
                        stats[ctx[len(ctx)-k:]][c]+=1
        @functools.lru_cache(None)
        def surprisals(w):
            loss=np.zeros(3)
            for i,c in enumerate(w+'.'):
                ctx='.'+w[:i]
                p=1./N
                for k in range(9):
                    if k<=len(ctx):
                        ctr=stats[ctx[len(ctx)-k:]]
                        tau=2+len(ctr)
                        p=(ctr[c]+p*tau)/(ctr.total()+tau)
                    if k in [2,4,8]:
                        loss[[2,4,8].index(k)]-=math.log2(p)
            return loss
        for i,(d,row) in enumerate(zip(docs,words(docs))):
            if d['lang']==style:
                scores=np.array([surprisals(w) for w in row]).T
                for key,vec in zip(out,scores):
                    out[key].append((i,vec))
    return {k:np.stack([vec for _,vec in sorted(l)]) for k,l in out.items()}

def cache_scores(ww,base,span):
    out=[]
    for row,scores in zip(ww,base):
        ctr=Counter()
        res=[]
        for j,(w,s) in enumerate(zip(row,scores)):
            if j%span==0:
                ctr=Counter()
            # Exact token cache. 900 pseudo-observations under the base.
            p=(ctr[w]+900*2**(-s))/(j%span+900)
            res.append(-math.log2(p))
            ctr[w]+=1
        out.append(res)
    return np.array(out)

def write(dest,name,rows):
    with (dest/(name+'.tsv')).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(float(v),7) if isinstance(v,(float,np.floating)) else v for k,v in row.items()})

def ci(x,idx):
    x=x.astype(float)
    vec=x[idx].mean(axis=1)
    lo,hi,bl,bh=np.quantile(vec,[.025,.975,.025/6,1-.025/6])
    return dict(mean=x.mean(),lo95=lo,hi95=hi,lo_adj=bl,hi_adj=bh)

def report(train,docs,dest):
    dest.mkdir(parents=True,exist_ok=True)
    assert not set(d['id'] for d in train).intersection(d['id'] for d in docs)
    ww=np.array(words(docs))
    losses=ngram_scores(train,docs)
    for kind in MODELS:
        losses[kind]=score(docs,kind)
    for span in [50,300]:
        losses[f'cache_{span}']=cache_scores(ww,losses['word'],span)
    avs={k:l.mean(1) for k,l in losses.items()}
    tail={'word_tail':losses['word'][:,150:].mean(1),
          'cache_tail':losses['cache_300'][:,150:].mean(1),
          'profile_tail':profile_score(train,docs).mean(1)}
    langs=np.array([p['lang'] for p in docs])
    rng=np.random.default_rng(801317)
    idx=np.concatenate([rng.choice(ix,size=(40000,len(ix))) for lang in np.unique(langs)
                        for ix in [np.flatnonzero(langs==lang)]],axis=1)
    allpairs=PAIRS+[('word','cache_300'),('cache_50','cache_300'),('markov_2','markov_4'),('markov_4','markov_8')]
    write(dest,'models',[dict(model=m,bits_word=v.mean(),bits_char=300*len(v)*v.mean()/sum(len(w)+1 for w in ww.flat),
                              **{s:v[langs==s].mean() for s in np.unique(langs)}) for m,v in avs.items()])
    avs.update(tail)
    allpairs += [('word_tail','profile_tail'),('cache_tail','profile_tail')]
    write(dest,'pairs',[dict(left=a,right=b,main=int((a,b) in PAIRS),**ci(avs[a]-avs[b],idx),
                             positive=int((avs[a]>avs[b]).sum())) for a,b in allpairs])
    pos=np.arange(300)
    pf=np.vectorize(lambda w:'p' in w or 'f' in w)(ww)
    em=np.char.endswith(ww,'m')
    first=pos%50<10
    last=pos%10==9
    measures={
        'pf_open':pf[:,pos%50==0].mean(1),
        'pf_first_rest':pf[:,first&(pos%10!=0)].mean(1),
        'pf_regular':pf[:,~first].mean(1),
        'm_last':em[:,last].mean(1),
        'm_rest':em[:,~last].mean(1),
        'len_open':np.char.str_len(ww[:,pos%50==0]).mean(1),
        'len_last':np.char.str_len(ww[:,pos%50==49]).mean(1),
        'len_regular':np.char.str_len(ww[:,~first&~last]).mean(1),
        'oov_chars':np.array([sum(c not in VOC for w in row for c in w) for row in ww])
    }
    a=pos[:-1]
    pairs={'line':a[a%10!=9],'wrap':a[(a%10==9)&(a%50!=49)],'para':a[a%50==49]}
    for name,t in pairs.items():
        measures['rep_'+name]=np.mean(ww[:,t]==ww[:,t+1],1)
        # Compare with the same target position from other paragraphs on the same page.
        measures['within_'+name]=np.mean([(ww[:,t]==ww[:,(t+1+offset)%300]).mean(1)
                                         for offset in (50,100,150,200,250)],0)
        cross=[]
        for p,l in enumerate(langs):
            other=np.flatnonzero((langs==l)&(np.arange(len(langs))!=p))
            cross.append((ww[p,t]==ww[other][:,t+1]).mean() if len(other) else np.nan)
        measures['cross_'+name]=np.array(cross)
    for k in [1,2,3,4,5]:
        measures[f'rep_lag_{50*k}']=(ww[:,50*k:]==ww[:,:-50*k]).mean(1)
    write(dest,'diagnostic',[dict(metric=k,**ci(v,idx)) for k,v in measures.items()])
    write(dest,'diagnostic_pairs',[dict(left=a,right=b,**ci(measures[a]-measures[b],idx)) for a,b in
                                    [('pf_open','pf_first_rest'),('pf_first_rest','pf_regular'),('m_last','m_rest')]
                                    +[(group+'_'+k,ref+'_'+k) for k in pairs for group,ref in
                                      [('rep','cross'),('rep','within'),('within','cross')]]])
    write(dest,'pages',[dict(id=p['id'],lang=p['lang'],**{k:v[i] for k,v in {**avs,**measures}.items()}) for i,p in enumerate(docs)])

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source',help='internal or path to a new JSONL')
    ap.add_argument('out',type=Path)
    opt=ap.parse_args()
    train,control=split()
    if opt.source=='internal':
        docs=control
    else:
        docs=load(Path(opt.source))
        assert not {p['id'] for p in docs}.intersection(d['id'] for d in train+control)
    report(train,docs,opt.out)
