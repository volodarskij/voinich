from common import *
from fit import solve
from concurrent.futures import ThreadPoolExecutor


def at(w,index):
    return w[index%len(w)]


def lcp(w,p):
    return next((i for i,(u,v) in enumerate(zip(w,p)) if u!=v),min(len(w),len(p)))


def residue(w,p):
    counts=Counter(p)
    out=''
    for c in w:
        if counts[c]:
            counts[c]-=1
        else:
            out+=c
    return out


CUSTOM={
    'lenPrev':lambda w,p,i,j,s,t,f:at(w,max(0,len(p)-1)),
    'lenPrevBack':lambda w,p,i,j,s,t,f:at(w[::-1],max(0,len(p)-1)),
    'afterPrev':lambda w,p,i,j,s,t,f:at(w,len(p)),
    'different':lambda w,p,i,j,s,t,f:at(w,max(0,len(set(p))-1)),
    'repeats':lambda w,p,i,j,s,t,f:at(w,len(p)-len(set(p))),
    'prefixWrap':lambda w,p,i,j,s,t,f:at(w,lcp(w,p)),
    'suffixWrap':lambda w,p,i,j,s,t,f:at(w[::-1],lcp(w[::-1],p[::-1])),
    'rowCount':lambda w,p,i,j,s,t,f:at(w,t),
    'flowCount':lambda w,p,i,j,s,t,f:at(w,s),
    'flowIndex':lambda w,p,i,j,s,t,f:at(w,i),
    'rowIndexBack':lambda w,p,i,j,s,t,f:at(w[::-1],j),
    'zig':lambda w,p,i,j,s,t,f:w[0 if j%2==0 else -1],
    'zag':lambda w,p,i,j,s,t,f:w[-1 if j%2==0 else 0],
    'residue':lambda w,p,i,j,s,t,f:residue(w,p),
    'missing':lambda w,p,i,j,s,t,f:residue(p,w),
    'residue1':lambda w,p,i,j,s,t,f:residue(w,p)[:1],
    'missing1':lambda w,p,i,j,s,t,f:residue(p,w)[:1]
}


def hide():
    rng=random.Random(6266)
    key=dict(zip(ABC,rng.sample(EVA,K)))
    plain=iter(''.join(corpora()[1]['la']))
    source={name:(k,page,ws) for k,part in enumerate(sample('ms')[0]) for page,name,ws,_ in part}
    result=[[],[],[]]
    page0=''
    n=0
    for row in corpus.iv.read('ZL'):
        if not row.kind.startswith('P'):
            continue
        k,page,ws=source[row.name]
        assert ws==row.words
        if page0!=page:
            n=0
        page0=page
        line=[]; actual=[]
        for w in ws:
            if w:
                c=next(plain)
                i=max(0,n-1)%len(w)
                line.append(w[:i]+key[c]+w[i+1:])
                actual.append(c)
            else:
                line.append('')
                actual.append('')
            n=len(w)
        result[k].append((page,row.name,line,actual))
    return result


def trials(parts,freq):
    for name in CUSTOM:
        flows=[[encode(b,EVA) for b,_,_ in extract(lines,name,freq) if len(b)>=3]
               for lines in parts[:2]]
        for lang in LANGS:
            for reverse in [False,True]:
                yield name,lang,reverse,*flows


def assess(parts,freq,win,lang):
    seq=extract(parts[2],win['rule'],freq)
    flow=[(s[::-1] if win['reverse'] else s).translate(str.maketrans(EVA,win['key']))
          for s,_,_ in seq]
    outcome=score([encode(s,ABC) for s in flow],model(win['lang'])[1])
    truth=''.join(c for _,_,_,row in parts[2] for c in row)
    found=''.join(flow)
    good=sum(a==b for a,b in zip(found,truth)) if lang and len(found)==len(truth) else ''
    return dict(case=lang or 'ms',rule=win['rule'],reverse=win['reverse'],
                lang=win['lang'],key=win['key'],selection=win['gain'],
                **outcome,correct=good,letters=len(found))


def run():
    RULES.update(CUSTOM)
    for lang in LANGS:
        model(lang)
    rows=[]
    for case in ('ms','shuffle','hidden'):
        parts=hide() if case=='hidden' else sample(case)[0]
        freq=Counter(''.join(w for _,_,ws,_ in parts[0] for w in ws))
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes=list(pool.map(solve,trials(parts,freq)))
        write(outcomes,'index_'+case+'.tsv')
        win=max(outcomes,key=lambda r:r['gain'])
        result=assess(parts,freq,win,case)
        print(result,flush=True)
        rows.append(result)
    write(rows,'index_scores.tsv')


if __name__=='__main__':
    run()
