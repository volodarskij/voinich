"""Pay for extra freedom on the same side, the original six and previously unseen types."""
from folio import *
import gzip,sys
from unbounded import SIX,tokens
sys.path.insert(0,str(B.parent/'aliases'))
from coverage import datasets
from samples import check,fol
from itertools import chain
MAPPING=SIG+['X']
FAMILY=ORDER+LOCAL
TEST=['qok','ok','qot','ot']
SIMPLE='y ey eey edy eedy'.split()
RICH=SIMPLE+['eody','eeody']
def getkeys():
    rev=next(r for r in csv.DictReader((B/'local_examples.tsv').open(),delimiter='\t') if r['reverse']=='1')
    yield 'rev',tuple(rev[k] for k in SIG)+(rev['o'],)
    with gzip.open(B/'local_keys.txt.gz','rt') as f:
        for line in f:
            m,*v=line.split()
            yield m,tuple('' if x=='-' else x for x in v)
def raw(w):
    # The all16 fit defines X by the literal context o before dy.
    return w.replace('ody','Xdy')
def render(w,k,rev=False):
    x=dec(raw(w),k)
    return x[::-1] if rev else x
def extendable(word):
    parts=tuple(check.re.findall(r'c[ktpf]h|[cs]h|i{1,3}n|ee+|.',word))
    return len(parts)>=4 and set(parts)<=set(SIG)
def corpus():
    source=dict(datasets())
    primary=source['f66r']
    assert {w for row in primary.values() for w in row if w and set(w)<=set('qokedy')}==set(FAMILY)
    sample=Counter(w for row in primary.values() for w in row if w in FAMILY)
    assert sum(sample.values())==28
    yield 'f66r',sample
    for name in ['open56','strict','ZL','IT']:
        rows=source[name]
        local=Counter(w for a,row in rows.items() if fol(a)!='f66' for w in row if extendable(w) and w not in FAMILY)
        if name=='open56':prior=set(local)
        if name!='open56':local=Counter({w:n for w,n in local.items() if w not in prior})
        yield name,local

def lefts(db):
    w=sorted(db)
    @lru_cache(maxsize=16384)
    def after(prefix):
        a=bisect_left(w,prefix);b=bisect_left(w,prefix+'{')
        return [s[len(prefix):] for s in w[a:b] if len(s)>len(prefix)]
    return after
def ext_one(c,after,label,identity,v):
    # For reverse keys work in the reversed dictionary. Same equations.
    k=dict(zip(MAPPING,v));q,o,h,e,b,d,y,x=v
    suffix=b+d+y
    candidates=[s[:-len(suffix)] for s in after(o) if s.endswith(suffix) and len(s)>len(suffix)]
    assert suffix
    ar=[s for s in after(q+o+h) if len(s)>=2]
    # qokar and qokeedar on the very same side both contain the same a+r.
    keep_ar=[u for u in ar if q+o+h+b+d+u in c]
    def common(xs,ys):
        # If both suffixes have length at least 2, sharing one letter is sufficient.
        return next(((u,w) for u in xs for w in ys if u[0]==w[0]),())
    sides='oteedy qotedy qotey qoty oteody otey oteey qoteeod'.split()
    good=[];six_ex=[]
    for t in candidates:
        key={**k,'t':t}
        assert dec('oteedy',key) in c
        ai=[s for s in after(q+o+t) if len(s)>=2]
        pair=common(ar,ai)
        f=[dec(raw(w),key) in c for w in sides]
        test=[p+s for p in ['qot','ot'] for s in RICH]
        ww=[dec(raw(w),key) in c for w in test]
        n10=sum(inbank for w,inbank in zip(test,ww) if w not in ('oteody','oteeody','qoteody','qoteeody'))
        report=[1,int(t!=h),int(bool(pair)),int(bool(pair) and t!=h),int(bool(common(keep_ar,ai)) and t!=h),int(all(f[:7])),int(all(f)),int(all(f) and t!=h),int(n10==10),int(n10==10 and t!=h),int(all(ww)),int(all(ww) and t!=h)]
        good.append(report)
        if pair and t!=h:
            ar1,ai1=pair
            arg={**key,'a':ar1[0],'r':ar1[1:],'iin':ai1[1:]}
            rendered=[dec(w,arg) for w in SIX]
            assert all(w in c for w in rendered)
            six_ex.append([label,identity,t,ar1,ai1,*[(w[::-1] if label=='rev' else w) for w in rendered]])
    counts=[sum(col) for col in zip(*good)] if good else [0]*12
    return [label,identity,len(ar),len(keep_ar),*counts],six_ex
def main():
    c=banks()
    samp=dict(corpus())
    words=sorted(set.union(*(set(t) for t in samp.values())))
    seq={w:[MAPPING.index(s) for s in tokens(raw(w))] for w in words}
    allkeys=defaultdict(list)
    for m,v in getkeys():allkeys[m].append(v)
    print('samples',[(name,len(s),sum(s.values())) for name,s in samp.items()])
    stats=[];outputs=[];test=[];requested=[];pre=[]
    for m,vs in allkeys.items():
        scores=[]
        for i,v in enumerate(vs):
            key=dict(zip(MAPPING,v))
            decoded={w:''.join(v[t] for t in seq[w]) for w in words}
            if m=='rev':decoded={w:x[::-1] for w,x in decoded.items()}
            flag={w:c.get(x,0) for w,x in decoded.items()}
            assert all(flag[w] for w in FAMILY)
            if m=='X' or len(vs)<=1:
                outputs.extend([m,i,w,x,flag[w],*[t[w] for t in samp.values()]] for w,x in decoded.items())
            result=[]
            for sample,s in samp.items():
                hit=[w for w in s if flag[w]]
                result.extend([len(hit),len({decoded[w] for w in hit}),sum(s[w] for w in hit),sum(bool(flag[w]&8) for w in s)])
            scores.append(result)
            if len(vs)<=20:pre.append([m,i,*[t or '-' for t in v],*result])
        pick=max(range(len(vs)),key=lambda i:(scores[i][4],scores[i][6],-i))
        for j,(name,s) in enumerate(samp.items()):
            vals=[max(x[4*j+k] for x in scores) for k in range(4)]
            stats.append([m,len(vs),name,len(s),sum(s.values()),pick,*scores[pick][4*j:4*j+4],*vals])
        print(m,len(vs),'best fit on open56',scores[pick][:12], 'strict maximum types',max(r[8] for r in scores),flush=True)
    for rev in [False,True]:
        db=set(w[::-1] for w in c) if rev else set(c)
        after=lefts(db)
        for m,vs in allkeys.items():
            if (m=='rev')!=rev or len(vs)>20:continue
            for i,v in enumerate(vs):
                one,examples=ext_one(db,after,m,i,v)
                test.append(one)
                if examples:requested.append(examples[0])
                if m in ('rev','X','e'):print('extension',*one)
    write('new_types.tsv','mode count sample types tokens chosen hits distinct token_hits medieval oracle_hits oracle_distinct oracle_tokens oracle_medieval',stats)
    write('all16_open.tsv','mode id word reading mask '+' '.join(samp),outputs)
    write('chosen.tsv','mode id '+' '.join(MAPPING)+' '+' '.join(f'{name}_{key}' for name in samp for key in ['types','unique','tokens','medieval']),pre)
    write('t_search.tsv','mode id ar joint_ar T T_diff six six_diff six_jointAr_diff seven_on_f66 eight_on_f66 eight_diff plus10 plus10_diff plus14 plus14_diff',test)
    write('six_examples.tsv','mode id t ar aiin '+' '.join(SIX),requested)
if __name__=='__main__':main()
