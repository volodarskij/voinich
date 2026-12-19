"""Intersections for held-out words. Run with python3 -B run.py."""
import os
for n in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[n] = '1'
import csv, re, hashlib
from collections import defaultdict, Counter
from pathlib import Path
from dataclasses import dataclass
import numpy as np
B = Path(__file__).resolve().parent
S = B.parents[1] / 'sha_meaning'
SOURCE = B.parents[1] / 'stage61/out/manuscript.tsv'
BASIC = re.compile('[oeaydiklrtnqshcpfmg]+')

def paragraphs(mode):
    # Semantics of sha_meaning/loci.py. Keep empty slots and all separators.
    ed = mode[:2]
    with SOURCE.open(encoding='utf8',newline='') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            src=r[ed]
            if not src or not r[ed+'_type'][1:].startswith('P'):
                continue
            text = re.sub(r'<![^>]*>|<[%$]>|<@H=[^>]+>', '', src).strip()
            text = re.sub(r'\[[^\]]*\]', '?', text).replace('{','').replace('}','')
            if mode=='ZL+':
                text=text.replace(',','')
            items=re.split(r'(<->|<~>|[.,]|\s+)', text.strip('., '))
            ws=[w if BASIC.fullmatch(w) else '' for w in items[::2]]
            yield r['page'],r['locus'],int('<%>' in src),ws,['']+items[1::2]+['']

def write(file, rows):
    with (B / file).open('w', encoding='utf8', newline='') as f:
        out = csv.writer(f, delimiter='\t', lineterminator='\n')
        out.writerows(rows)

def records(mode):
    with (S / 'page_meta.tsv').open(encoding='utf8') as f:
        quire = {r['page']:r['quire'] for r in csv.DictReader(f, delimiter='\t')}
    lineno = Counter()
    for pg, line, top, ws, gaps in paragraphs(mode):
        lineno[pg] += 1
        n = len(ws)
        for i, w in enumerate(ws):
            if not w: continue
            left = ws[i-1] if i and gaps[i]=='.' else ''
            right = ws[i+1] if i<n-1 and gaps[i+1]=='.' else ''
            pos = 'single' if n==1 else 'start' if i==0 else 'end' if i==n-1 else str(3*i//n)
            ok = n>1 and (bool(left) or i==0) and (bool(right) or i==n-1)
            yield Row(quire[pg],pg,line,i+1,lineno[pg]%2,pos+str(top),left,right,w,ok)

@dataclass(frozen=True)
class Row:
    q:str
    page:str
    line:str
    number:int
    parity:int
    pos:str
    left:str
    right:str
    word:str
    valid:bool
    @property
    def scope(self):
        return 'interior' if self.pos[0].isdigit() else self.pos[:-1]

def shape(w):
    # Character count of the candidate, never the missing actual word.
    n=len(w)
    return (w[0],w[-1], 0 if n<=3 else 1 if n<=5 else 2 if n<=7 else 3)

levels=(.75,.90,.95)
def sets(weights):
    order=np.sort(weights)[::-1]
    cum=np.cumsum(order)
    thresholds=order[np.searchsorted(cum, cum[-1]*np.array(levels))]
    return weights[None,:]>=thresholds[:,None]

def score_rank(z, idx):
    if idx<0: return (0,0)
    return int(np.count_nonzero(z>z[idx]))+1, int(np.count_nonzero(z>=z[idx]))

def credit(r, k):
    lo, hi = r
    return 0. if hi==0 or k<lo else 1. if k>=hi else (k-lo+1)/(hi-lo+1)

def fit(train):
    freq=Counter(r.word for r in train)
    vocabulary=sorted(freq,key=lambda w:(-freq[w],w))
    ids={w:i for i,w in enumerate(vocabulary)}
    ranks={}
    for i,w in enumerate(vocabulary,1):
        ranks.setdefault(freq[w],[i,i])[1]=i
    base_rank=[ranks[freq[w]] for w in vocabulary]+[(0,0)]
    f=np.array([freq[w] for w in vocabulary],float)/len(train)
    def model(feature, context, smoothing):
        tot=Counter(feature(r.word) for r in train)
        cond=defaultdict(Counter)
        for r in train:
            c=context(r)
            if c: cond[c][feature(r.word)]+=1
        missing= np.ones(len(f))
        ans=defaultdict(lambda: missing)
        for c,h in cond.items():
            ratio={a:(h[a]*len(train)/mass+smoothing)/(h.total()+smoothing) for a,mass in tot.items()}
            ans[c]=np.array([ratio[feature(w)] for w in vocabulary])
        return ans
    L=model(lambda w:w[0],lambda r:r.left[-1:],32)
    R=model(lambda w:w[-1],lambda r:r.right[:1],32)
    P=model(shape,lambda r:r.pos,50)
    def masks(model):
        absent=np.ones((len(levels),len(f)),bool)
        return defaultdict(lambda:absent,{c:sets(f*a) for c,a in model.items()})
    return vocabulary,ids,f,base_rank,L,R,P,masks(L),masks(R),masks(P)

methods=('L','R','P','C','LR','LRP','PC','ALL','ALL75','ALL95')
def fold(train,test,examples):
    vocab,ids,f,base_rank,L,R,P,ml,mr,mp=fit(train)
    local=defaultdict(list)
    tasks=defaultdict(list)
    for r in test:
        if r.word in ids: local[r.page,1-r.parity].append(ids[r.word])
        if r.valid: tasks[r.page,r.parity,r.pos].append(r)
    cache={}
    for (page,parity,pos),rows in tasks.items():
        key=page,parity
        if key not in cache:
            cnt=np.bincount(local[key],minlength=len(f))
            c=(cnt/f+100.)/(cnt.sum()+100.)
            cache[key]=c,sets(c*f)
        c,mc=cache[key]
        pc=f*P[pos]*c
        pm=mp[pos][1]
        other=np.array([ids[r.word] for r in rows if r.word in ids],int)
        for r in rows:
            a,b=r.left[-1:],r.right[:1]
            lm,rm=ml[a],mr[b]
            lr=lm[1]&rm[1]
            lrp=lr&pm
            both=pm&mc[1]
            choose=lm&rm&mp[pos]&mc
            m=np.array([lm[1],rm[1],pm,mc[1],lr,lrp,both,choose[1],choose[0],choose[2]])
            scores=pc*L[a]*R[b]
            # No use of the target in the filters or scores above.
            idx=ids.get(r.word,-1)
            sizes=m.sum(axis=1)
            hit=m[:,idx] if idx>=0 else np.zeros(len(methods),int)
            null=m[:,other].sum(axis=1)/len(rows)
            br=base_rank[idx]
            ref=[credit(br,n) for n in sizes]
            sr,pr=score_rank(scores,idx),score_rank(pc,idx)
            if r.line in ('f84r.22','f114v.14','f111r.13'):
                order=np.argsort(-scores,kind='stable')
                show=lambda ids:' '.join(vocab[j] for j in ids[:20])
                examples.append([r.line,r.number,r.left,r.right,r.word,len(f),int(idx>=0),
                                 *sizes[:8],int(hit[7]),sr[0],sr[1],show(order),show(order[choose[1][order]])])
            yield r, [len(f),int(idx>=0),*br,*sr,*pr,len(rows),
                      *sizes,*hit,*ref,*null,
                      credit(sr,sizes[7]),credit(pr,sizes[7]),
                      *[credit(rank,k) for k in (1,5,20,100) for rank in (br,pr,sr)]]

names=['V','known','freq_low','freq_high','soft_low','soft_high','pc_low','pc_high','group_n']
names+=[m+'_'+k for k in ('n','hit','ref','null') for m in methods]
names+=['soft_K','pc_K']+[k+'_'+str(t) for t in (1,5,20,100) for k in ('freq','pc','soft')]
summary=[['mode','scope','subset','method','cases','known','mean_vocab','mean_n','median_n','q10_n','q90_n',
          'hit','rate','rate_known','freq_rate','gain_pp','perm_rate','vs_perm_pp','pc_equal_K','soft_equal_K']]
top=[['mode','scope','subset','K','n','freq','pc','soft','soft_minus_freq_pp','soft_minus_pc_pp']]
totals=[['mode','all_P','types','sides','quires','tested','interior','start','end']]
def summarize(mode,queries,x):
    data=dict(zip(names,x.T))
    q=np.array([r.q for r in queries])
    scopes=np.array([r.scope for r in queries])
    for scope in ('interior','start','end'):
        for subset in ('all','outside_MT',*np.unique(q)):
            cond=(scopes==scope)
            if subset=='outside_MT':cond &= (q!='M')&(q!='T')
            elif subset!='all':cond &= q==subset
            n=cond.sum()
            if not n:continue
            def avg(name): return data[name][cond].mean()
            known=int(data['known'][cond].sum())
            for m in methods:
                widths=data[m+'_n'][cond]
                hits=int(data[m+'_hit'][cond].sum())
                lo,med,hi=np.quantile(widths,[.1,.5,.9])
                f=avg(m+'_ref')
                null=avg(m+'_null')
                summary.append([mode,scope,subset,m,n,known,round(avg('V'),1),round(widths.mean(),2),
                                med,lo,hi,hits,round(hits/n,6),round(hits/known,6) if known else '',
                                round(f,6),round((hits/n-f)*100,4),round(null,6),round((hits/n-null)*100,4),
                                round(avg('pc_K'),6) if m=='ALL' else '',round(avg('soft_K'),6) if m=='ALL' else ''])
            for k in (1,5,20,100):
                f,p,s=[avg(tag+'_'+str(k)) for tag in ('freq','pc','soft')]
                top.append([mode,scope,subset,k,n,*[round(v,6) for v in (f,p,s,(s-f)*100,(s-p)*100)]])

def main():
    checks=[SOURCE,S/'page_meta.tsv']
    (B/'sources.sha256').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+os.path.relpath(p,B)+'\n' for p in checks))
    for mode in ('ZL','IT','ZL+'):
        rec=list(records(mode))
        queries=[];x=[]
        examples=[['line','slot','left','right','answer','vocabulary','known',*methods[:8],
                   'kept','soft_rank_min','soft_rank_max','soft_top20','hard_first20_by_soft']]
        for q in sorted(set(r.q for r in rec)):
            train=[r for r in rec if r.q!=q]
            test=[r for r in rec if r.q==q]
            for r,row in fold(train,test,examples):
                queries.append(r);x.append(row)
        assert len(queries)==sum(r.valid for r in rec)
        totals.append([mode,len(rec),len(set(r.word for r in rec)),len(set(r.page for r in rec)),
                       len(set(r.q for r in rec)),len(queries),*[sum(r.scope==s for r in queries) for s in ('interior','start','end')]])
        x=np.array(x,float)
        assert x.shape==(len(queries),len(names))
        d=dict(zip(names,x.T))
        assert np.all(d['ALL75_n']<=d['ALL_n']) and np.all(d['ALL_n']<=d['ALL95_n'])
        assert np.all(d['ALL_hit']==d['L_hit']*d['R_hit']*d['P_hit']*d['C_hit'])
        assert np.all(d['ALL_hit']<=d['known'])
        summarize(mode,queries,x)
        write('examples_'+mode+'.tsv',examples)
        keep=list(range(9))+[names.index(t) for t in ['L_n','R_n','P_n','C_n','LR_n','LRP_n','ALL_n','ALL_hit','ALL_ref','ALL_null','pc_K','soft_K']]
        def tables():
            yield ['quire','page','line','slot','scope','pos','parity','left','right','answer',*[names[j] for j in keep]]
            for r,row in zip(queries,x):
                yield [r.q,r.page,r.line,r.number,r.scope,r.pos,r.parity,r.left,r.right,r.word,
                       *[format(row[j],'.8g') for j in keep]]
        write('cases_'+mode+'.tsv',tables())
        print(totals[-1],flush=True)
        for fn,z in [('summary',summary),('top',top),('counts',totals)]:write(fn+'.tsv',z)

if __name__=='__main__':main()
