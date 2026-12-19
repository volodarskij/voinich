"""What do the tied optimum solutions predict outside the two fitted grids?"""
from shared import *
from math import log2
from itertools import permutations,product
from cores import pairs
from optimize import printable
GROUP=('qok','ok','sh','ch','ot')
ENDS=ALT+SUF[:-1]
def controls():
    fol=lambda a:re.match('f[0-9]+',a)[0]
    skip={fol(a) for g in json.loads((LEX/check.P).read_text()) for p in g for a in p}
    return {'open56':Counter(''.join(w) for w in original()),**{v:Counter(w for r in check.c.iv.read(v) if r.kind.startswith('P') and fol(r.p) not in skip for w in r.words if w) for v in ['ZL','IT']}}
def oriented(key):
    for p,q in permutations((key['starts']['qok'],key['starts']['ok'])):
        for h,t in permutations((key['starts']['ch'],key['starts']['ot'])):
            for a in permutations(sorted(set(key['a'])-{key['v'][0]})):
                yield dict(zip(GROUP,(p,q,key['starts']['sh'],h,t))),{**key['ends'],**dict(zip(ALT[1:],a))}

def prob(c,p,s,words=ENDS):
    counts={z:c[p+s[z]]+.5 for z in words}
    return {z:v/sum(counts.values()) for z,v in counts.items()}
def score(c,ps,trade):
    return sum(c[p+s]*log2(trade[p][s]) for p in ps for s in ENDS)
def model(c,stems,ends):return {p:prob(c,t,ends) for p,t in stems.items()}
def baseline(c,ps):
    weights={s:.5+sum(c[p+s] for p in ps) for s in ENDS}
    return {p:{s:v/sum(weights.values()) for s,v in weights.items()} for p in GROUP}
def ext(ends,base,addon):
    y=ends['y']
    s=ends[addon+'y']
    if s.endswith(y):return s[:len(s)-len(y)]+base
    if y.endswith(s):
        cut=y[:len(y)-len(s)]
        return base[len(cut):] if base.startswith(cut) else None
    raise AssertionError
def encode(xs):return ','.join(printable(s) for s in xs)

def main():
    keys=json.loads((B/'keys.json').read_text())
    c=next(c for name,c in bank() if name=='LatinAll')
    obs=controls();train=obs['open56']
    seen={r['word'] for r in csv.DictReader((B/'cells.tsv').open(),delimiter='\t')}
    actual={r['ending'] for r in csv.DictReader((B/'rectangles.tsv').open(),delimiter='\t') if r['rows']=='5'}
    extra=[(p,ins,s) for p in GROUP for ins,s in [('e','al'),('e','ar'),('eed','ain')] if p+ins+s not in seen]
    assert len(extra)==11 and all(ins+s in actual for p,ins,s in extra)
    assert all(p+ins+'am' not in seen for p in GROUP for ins in ('','ed'))
    raw=pairs(c,True)
    rec=[];preds=[];allsets=[];bound=[]
    for key in keys:
        v=key['ends']
        ps=[key['starts'][p] for p in GROUP]
        pool=Counter(s for p in ps for s in raw[p])
        fixed=set(v.values())
        free=sorted(set(pool)-fixed,key=lambda s:(-pool[s],s))
        # Unseen endings are allowed even if absent in the dictionary.
        limit=sum(pool[s] for s in fixed)+sum(pool[s] for s in free[:22])
        complete=sum(n==5 for n in pool.values())
        am=[]
        for s in free:
            aug=ext(v,s,'ed')
            if aug is None or aug in fixed or aug==s:continue
            am.append((pool[s]+pool[aug],s,aug))
        # If am itself has zero coverage, it can still have up to five edam hits.
        for aug in free:
            y=v['y'];d=v['edy']
            if d.endswith(y):
                x=d[:len(d)-len(y)]
                if not aug.startswith(x):continue
                s=aug[len(x):]
            else:s=y[:len(y)-len(d)]+aug
            if s in fixed or s==aug:continue
            am.append((pool[s]+pool[aug],s,aug))
        best=max(n for n,_,_ in am)
        possible=sorted({(s,t) for n,s,t in am if n==best})
        print(key['id'],'full common',complete,'max cells incl fixed9',limit,'/155','am max',best,'of 10',possible[:5])
        bound.append([key['id'],complete,limit,best,len(possible),' '.join(encode(t) for t in possible)])
        for k,(stems,ends) in enumerate(oriented(key)):
            name=key['id']+'-'+str(k+1)
            a=model(c,stems,ends)
            miss=[]
            for p,ins,s in extra:
                u=ext(ends,ends[s],ins)
                w=p+ins+s
                reading=stems[p]+u if u is not None else '!'
                preds.append([name,w,reading,c[reading],*[z[w] for z in obs.values()]])
                if not c[reading]:miss.append(w)
            rec.append([name,*stems.values(),*[printable(ends[s]) for s in ENDS],11-len(miss),*[round(score(z,GROUP,a),5) for z in obs.values()]])
            allsets.append((name,stems,ends,a))
    write('upper.tsv','id full_suffixes relaxed_max_of_155 am_max_of_10 tied pairs',bound)
    write('added.tsv','variant word generated dictionary_count open56 ZL IT',preds)
    write('variants.tsv','variant '+' '.join(GROUP+ENDS)+' hits_of_11 open56_loglik ZL_loglik IT_loglik',rec)
    out=[]
    for kind in ['6','7']:
        opts=[a for a in allsets if a[0].startswith(kind)]
        print(kind,'11 new hit counts',sorted(Counter(row[-4] for row in rec if row[0].startswith(kind)).items()))
        for hidden in ('*',*GROUP):
            fit=[p for p in GROUP if p!=hidden]
            test=[hidden] if hidden!='*' else GROUP
            top=max(opts,key=lambda x:score(train,fit,x[3]))
            base=baseline(train,fit)
            for src,cipher in obs.items():
                n=sum(cipher[p+s] for p in test for s in ENDS)
                gain=lambda x:score(cipher,test,x[3])-score(cipher,test,base)
                best=max(opts,key=gain)
                hits=lambda m:sum(cipher[p+max(ENDS,key=lambda s:m[p][s])] for p in test)
                item=[kind,hidden,src,n,top[0],hits(top[3]),hits(base),round(gain(top)/n,6),best[0],round(gain(best)/n,6)]
                if hidden=='*':print(*item)
                out.append(item)
    write('predict.tsv','loss hidden data n chosen hits baseline bits_gain oracle oracle_bits',out)
if __name__=='__main__':main()
