from inside import *
families={'K':('k','t'),'C':('ch','sh'),'G':('ckh','cth')}
lookup={c:(f,i) for f,p in families.items() for i,c in enumerate(p)}

def encode(w):
    key=[]
    bits=[]
    for c in units(w):
        if c in lookup:
            f,z=lookup[c]
            key.append(f)
            bits.append(z)
        else:key.append(c)
    return tuple(key),tuple(bits)

def decode(key,bits):
    it=iter(bits)
    return ''.join(families[c][next(it)] if c in families else c for c in key)

def run_forms(b):
    events=[]
    forms=defaultdict(Counter)
    for r in read(b):
        if r.kind!='P0':continue
        for w in r.words:
            if not w:continue
            key,bits=encode(w)
            assert decode(key,bits)==w
            if not bits:continue
            forms[key][w]+=1
            labels=[c for c in key if c in families]
            for i,z in enumerate(bits):
                events.append((r.q,r.lang,key,i,labels[i],(labels[i-1],bits[i-1]) if i else None,z))
    out=[dict(form=''.join(key),N=c.total(),variants=len(c),words=' '.join(f'{w}={n}' for w,n in c.most_common())) for key,c in forms.items()]
    write(D/f'{b}-forms.tsv',sorted(out,key=lambda r:-r['N']))
    print(b,len(forms),sum(len(c)>1 for c in forms.values()),sum(c.total() for c in forms.values()),sum(max(c.values()) for c in forms.values()))
    scores=[]
    for fold in sorted({r[0] for r in events}):
        counts=defaultdict(Counter)
        def keys(lang,key,i,f,prev):
            return [(lang,f),(lang,key,i),(lang,key,i,prev)]
        for q,lang,key,i,f,prev,z in events:
            if q!=fold:
                for k in keys(lang,key,i,f,prev):counts[k][z]+=1
        sums=defaultdict(Counter)
        for q,lang,key,i,f,prev,z in events:
            if q!=fold:continue
            a,c,t=[counts[k] for k in keys(lang,key,i,f,prev)]
            p=(a[1]+.5)/(a.total()+1)
            u=(c[1]+5*p)/(c.total()+5)
            v=(t[1]+10*u)/(t.total()+10)
            row=sums['later' if prev else 'first']
            row['N']+=1
            for name,prob in [('family',p),('form',u),('history',v if prev else u)]:
                row[name]-=log2(prob if z else 1-prob)
                row[name+'_correct']+=int((prob>=.5)==z)
        for stage,c in sums.items():scores.append(dict(fold=fold,stage=stage,**c))
    write(D/f'{b}-restore.tsv',scores)
    for stage in ['first','later']:
        rows=[r for r in scores if r['stage']==stage]
        n=sum(r['N'] for r in rows)
        print(stage,n,[round(sum(r[k] for r in rows)/n,5) for k in ['family','form','history','form_correct','history_correct']],sum(r['history']<r['form'] for r in rows))

if __name__=='__main__':
    for b in FILES:run_forms(b)
