"""Does the q form behave like a contextual alternative to a caption?"""
from collections import Counter, defaultdict
from functools import lru_cache
import random, math
import numpy as np
from loci import info, paragraphs, single_labels, corpus, M1, MODES, table
from reading import WORDS


FEATURES={'CD':lambda w:w in WORDS[2:4], 'q':lambda w:w.startswith('q'),
          'dy':lambda w:w.endswith('dy'), '5':lambda w:w in WORDS,
          'okedy':lambda w:w in ('okedy','okeedy'),
          **{v:(lambda w,t=v:w==t) for v in WORDS}}


def captions(mode):
    rows=[]; details=[]
    book=corpus(mode)
    bg=defaultdict(lambda:defaultdict(list))
    for p,label,k,ws,gaps in paragraphs(mode):
        for i,w in enumerate(ws):
            if w:
                bg[p]['all'].append(w)
                if i==0:bg[p]['first'].append(w)
                if i+1==len(ws):bg[p]['last'].append(w)
                if i and i+1<len(ws):bg[p]['inside'].append(w)
    for scope,kinds in [('bath',('Ln','Lt')),('bath_outside_M1',('Ln','Lt')),('Ln',('Ln',)),('Lt',('Lt',)),
                  ('Lz',('Lz',)),('Lf',('Lf',)),('Lc',('Lc',)),('all',())]:
        labels=[]
        for name,(k,ws) in book.items():
            if not k.startswith('L') or kinds and k not in kinds:continue
            pg=name.split('.')[0]
            if scope=='bath_outside_M1' and pg in M1:continue
            labels.append((pg,name,ws))
            if scope=='all':
                details.append((mode,name,k,len(ws),' '.join(w or '?' for w in ws),int(all(ws)),len(bg[pg]['all'])))
        for unit in ('single','all'):
            occ=[(p,w) for p,name,ws in labels for w in ws if w and (unit=='all' or len(ws)==1)]
            for f,fn in FEATURES.items():
                events=sum(fn(w) for p,w in occ)
                for slot in ('all','first','last','inside'):
                    per=Counter(p for p,w in occ if bg[p][slot])
                    valid=sum(per.values())
                    real=sum(fn(w) for p,w in occ if p in per)
                    npos=sum(len(bg[p][slot]) for p in per)
                    nwin=sum(fn(w) for p in per for w in bg[p][slot])
                    expect=sum(n*sum(map(fn,bg[p][slot]))/len(bg[p][slot]) for p,n in per.items())
                    rows.append((mode,scope,unit,f,len(occ),events,slot,len(per),valid,real,npos,nwin,round(expect,3)))
    return rows,details


def pool_id(p):
    section=info(p)['section']
    return 'M1' if p in M1 else 'M_other' if section=='B' else 'outside'


def pairs(mode):
    for pg,key,k,ws,gaps in paragraphs(mode):
        for i,w in enumerate(ws):
            positive=int(w.startswith('qo'))
            stem=w[positive:]
            if not stem.startswith('o') or len(stem)<4:continue
            prev=ws[i-1] if i else ''
            left='first' if not i else 'uncertain' if not prev or gaps[i]!='.' else 'y' if prev.endswith('y') else 'other'
            place='first' if not i else 'last' if i+1==len(ws) else 'middle'
            strict=int(place=='middle' and left in ('y','other') and gaps[i+1]=='.' and bool(ws[i+1]))
            yield pg,key,i+1,info(pg)['bifolio'],stem,positive,prev,left,place,strict


@lru_cache(maxsize=1000)
def distribution(a,b,c):
    # Number of q-prefixed forms placed at random in the a slots after y
    # among a+b appearances of this stem on this page, c with q overall.
    r=np.zeros(min(a,c)+1)
    for k in range(max(0,c-b),min(a,c)+1):
        r[k]=math.comb(a,k)*math.comb(b,c-k)/math.comb(a+b,c)
    return r


def conditional(data):
    strata=defaultdict(lambda:[0]*4)
    for p,bif,stem,positive,after_y in data:
        strata[p,bif,stem][(0 if after_y else 2)+(0 if positive else 1)]+=1
    null=np.ones(1); observed=0; expected=0
    informative=Counter();sheets=Counter()
    num=den=0
    for (p,g,s),(a,b,c,d) in strata.items():
        n=a+b+c+d
        if min(a+b,c+d,a+c,b+d)==0:continue
        mu=(a+b)*(a+c)/n
        obs=a-mu
        informative['strata']+=1
        informative['words']+=n
        sheets[g]+=obs
        num+=a*d/n;den+=b*c/n
        observed+=a
        expected+=mu
        null=np.convolve(null,distribution(a+b,c+d,a+c))
    assert abs(null.sum()-1)<1e-8
    pos=sum(x>1e-10 for x in sheets.values())
    neg=sum(x< -1e-10 for x in sheets.values())
    tail=sum(math.comb(pos+neg,i) for i in range(pos,pos+neg+1))/2**(pos+neg)
    return [informative['strata'],informative['words'], observed, round(expected,3),
            round(num/den,3) if den else ('inf' if num else 'n/a'),
            '%.5g'%null[observed:].sum(),pos,neg,'%.5g'%tail]


def attachment(mode,labels):
    source=defaultdict(set)
    for p,name,k,s in labels:
        source['L'].add(s)
        if k in ('Ln','Lt'):source['bath_L'].add(s)
    store=[];sets=defaultdict(list)
    for row in pairs(mode):
        p,name,idx,bif,stem,q,prev,left,place,ok=row
        group=pool_id(p)
        store.append((mode,*row,int(stem in source['L']),int(stem in source['bath_L'])))
        for scope in ['all',group]+(['bath'] if group!='outside' else []):
            for subset in ['all','L' if stem in source['L'] else 'not_L']+(['bath_L'] if stem in source['bath_L'] else [])+(
                         ['okedy_family'] if stem in ('okedy','okeedy') else [])+([stem] if stem in ('okedy','okeedy','otedy','oteedy') else []):
                sets[scope,subset].append(row)
    summary=[]
    for (scope,subset),rows in sorted(sets.items()):
        strict=[(p,bif,stem,q,left=='y') for p,name,idx,bif,stem,q,prev,left,place,ok in rows if ok]
        y=[q for p,bif,s,q,label in strict if label]
        rest=[q for p,bif,s,q,label in strict if not label]
        first=[r[5] for r in rows if r[8]=='first']
        last=[r[5] for r in rows if r[8]=='last']
        summary.append([mode,scope,subset,len(set(r[4] for r in rows)),len(rows),sum(r[5] for r in rows),
                        len(first),sum(first),len(last),sum(last),len(y),sum(y),len(rest),sum(rest),*conditional(strict)])
    return summary,store


def locality(mode,labels):
    vocabulary=defaultdict(set)
    for p,key,k,ws,gaps in paragraphs(mode):
        vocabulary[p].update(w for w in ws if w)
    raw=[];tests=[]
    for scope in ['bath','bath_outside_M1','plant','plant_Lf']:
        bank=defaultdict(list)
        kinds=('Ln','Lt') if scope.startswith('bath') else ('Lf','Lc') if scope=='plant' else ('Lf',)
        for p,name,k,s in labels:
            if k not in kinds or not vocabulary[p] or (scope.endswith('_M1') and p in M1):continue
            bank[p].append((name,s))
        pages=sorted(bank)
        n=len(pages)
        if not n:continue
        mat=np.zeros((3,n,n),dtype=np.int32)
        for i,p in enumerate(pages):
            for name,s in bank[p]:
                a=[t for t in pages if s in vocabulary[t]]
                b=[t for t in pages if 'q'+s in vocabulary[t]]
                raw.append([mode,scope,p,name,s,int(p in a),int(p in b),','.join(a),','.join(b)])
                for j,q in enumerate(pages):
                    mat[:,i,j]+=[int(q in a),int(q in b),int(q in a or q in b)]
        # Sample or exhaust all permutations of caption sets relative to paragraphs.
        import itertools
        if n<=8:
            idx=np.array(list(itertools.permutations(range(n))))
            extra=0
        else:
            rng=np.random.default_rng(411480)
            idx=np.argsort(rng.random((49999,n)),axis=1)
            extra=1
        for label,dist in zip(('exact','with_q','union'),mat):
            t=sum(map(len,bank.values()))
            same=int(np.trace(dist));mean=dist.sum()/n
            samples=dist[np.arange(n),idx].sum(axis=1)
            ge=int((samples>=same).sum())
            tests.append((mode,scope,label,n,t,same,round(mean,3),ge,len(samples),
                          round((ge+extra)/(len(samples)+extra),6)))
    return tests,raw


def run():
    labels=list(single_labels())
    table('label_o.tsv','page label type stem',labels)
    a,b,c,d,e,f=[],[],[],[],[],[]
    for mode in MODES:
        x,y=captions(mode);a.extend(x);b.extend(y)
        x,y=attachment(mode,labels);c.extend(x);d.extend(y)
        x,y=locality(mode,labels);e.extend(x);f.extend(y)
    table('label_bg.tsv','mode sample unit feature total hits slot pages matched matched_hits P_total P_hits P_expected',a)
    table('label_all.tsv','mode label type length text clear P_size',b)
    table('label_q.tsv','mode sample stems roots occurrences q first qfirst last qlast after_y q_y after_other q_other strata compared matched_q_y expected_q_y odds_MH hypergeom_tail sheets_pos sheets_neg sign_tail',c)
    table('label_q_positions.tsv','mode page line pos sheet stem q left ends place strict from_label from_bath_label',d)
    table('label_transfer.tsv','mode sample rule pages n matched expectation ge permutations tail',e)
    table('label_places.tsv','mode sample page label stem exact q pages_exact pages_q',f)


if __name__=='__main__':run()
