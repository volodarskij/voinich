"""Cross-validation by quire. Randomization conditions on the observed margins."""
import numpy as np
from collections import Counter,defaultdict
import csv,hashlib
from iv import B,read
D=B/'paths'
def save(name,rows):
    with (D/name).open('w') as out:
        t=csv.DictWriter(out,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
        t.writeheader()
        for r in rows:t.writerow({k:(float(format(float(v),".10g")) if isinstance(v,float) else v) for k,v in r.items()})
def rng(name):
    return np.random.default_rng(int(hashlib.sha256(name.encode()).hexdigest()[:8],16))
def pairdata(rs):
    d=defaultdict(list)
    for i,r in enumerate(rs):
        if r.kind=='P0' and r.lang in 'AB': main='dot'
        elif r.kind=='Cc': main='ring'
        elif r.kind=='Lz': main='labels'
        else:continue
        def add(tag,x,y,j):
            if x and y:d[tag].append((r.q,r.p,x,y,r.name,j))
        if main!='labels':
            for j,(a,b,s) in enumerate(zip(r.words,r.words[1:],r.cuts)):
                if s=='.':add(main,a,b,j+1)
                if s=='<->' and main=='dot':
                    add('gap',a,b,j+1)
                    if a!=b:add('nonrepeat',a,b,j+1)
                    if j>0 and j+2<len(r.words) and all(r.cuts[k]=='.' for k in [j-1,j+1]):add('inside',a,b,j+1)
        if i+1>=len(rs):continue
        n=rs[i+1]
        if r.p!=n.p or n.kind!=r.kind:continue
        if main=='labels' and n.marker=='&':
            add('labels',r.words[-1],n.words[0],len(r.words))
        if main=='dot' and not r.end and not n.start and n.marker=='+':
            add('wrap',r.words[-1],n.words[0],len(r.words))
            if '<->' in r.cuts and '<->' in n.cuts:
                a=r.cuts.index('<->')
                b=n.cuts.index('<->')
                add('columnL',r.words[a],n.words[0],a+1)
                add('columnR',r.words[-1],n.words[b+1],len(r.words))
    return d
def stacked(rows,ind):
    z=defaultdict(list)
    for r in rows:z[tuple(r[i] for i in ind)].append(r)
    return z
def maps(pairs):
    count=Counter((u[-1],v[0]) for _,_,u,v,*_ in pairs)
    cache={}
    for (q,),s in stacked(pairs,[0]).items():
        ct=count-Counter((u[-1],v[0]) for _,_,u,v,*_ in s)
        cache[q]=np.log2([[ct[chr(i+97),chr(j+97)]+.5 for j in range(26)] for i in range(26)])
    cache['-']=np.log2([[count[chr(i+97),chr(j+97)]+.5 for j in range(26)] for i in range(26)])
    return cache
def mid(s):
    return np.array([ord(x)-97 for x in s])
def couple(g,M,reverse=False):
    a,b=([r[j] for r in g] for j in (2,3))
    if reverse:a,b=b,a
    return M[mid([x[-1] for x in a])[:,None],mid([x[0] for x in b])[None,:]]
def shuffle_mat(c,reps,random):
    n=len(c)
    idx=np.arange(n)
    # Each row of perm is a separate uniform permutation.
    perm=random.permuted(np.broadcast_to(idx,(reps,n)),axis=1)
    return c[idx,perm].sum(axis=1)-n*c.mean()
def run(tag,clusters,reps=9999):
    gen=rng(tag)
    qs=defaultdict(lambda:[0,0,0,0.,np.zeros(reps)])
    for (q,*other),c in clusters:
        t=qs[q]
        n=len(c)
        t[0]+=n
        if n<2 or np.max(np.abs(c-c[:1]-c[:,:1]+c[0,0]))<1.e-8:continue
        t[1]+=n
        t[2]+=1
        t[3]+=np.trace(c)-n*c.mean()
        t[4]+=shuffle_mat(c,reps,gen)
    def stats(q,ts):
        n,k,h,obs,sims=[sum(col) for col in zip(*ts)]
        return dict(test=tag,Q=q,n=n,active=k,groups=h,logsum=float(obs),per_pair=float(obs/max(n,1)),
                    sd=float(sims.std()),p=float((1+(sims>=obs-1e-8).sum())/(reps+1)),B=reps)
    byq=[stats(q,[s]) for q,s in sorted(qs.items())]
    if not byq:return
    a=stats('all',qs.values())
    results.append(dict(**a,min_removed_score_only=float(a['logsum']-max(t['logsum'] for t in byq)),
                        q_positive=sum(t['logsum']>1e-8 for t in byq),q_active=sum(t['active']>0 for t in byq)))
    detail.extend(byq)
    print(tag,a['n'],a['active'],round(a['per_pair'],4),round(a['p'],5),results[-1]['q_positive'],results[-1]['q_active'])
def power(rows,cache):
    gap=stacked([r for r in rows['gap'] if r[0]!='A'],[0,1])
    ordinary=stacked(rows['dot'],[0,1])
    gen=rng('mix')
    # Sample same number of ordinary pairs per page. Permute a random 1-fraction subset.
    k=800
    for frac in (0.,.25,.5,.75,1.):
        scores=np.zeros(k)
        null=np.zeros(k)
        for key,items in gap.items():
            o=ordinary[key]
            n=min(len(items),len(o))
            if n<2:continue
            C=couple(o,cache[key[0]])
            take=gen.permuted(np.broadcast_to(np.arange(len(o)),(k,len(o))),axis=1)[:,:n]
            y=take.copy()
            num=gen.binomial(n,frac,k)
            for sz in np.unique(num):
                pick=num==sz
                y[pick,sz:]=gen.permuted(y[pick,sz:],axis=1)
            center=C[take[:,:,None],take[:,None,:]].sum(axis=(1,2))/n
            scores+=C[take,y].sum(axis=1)-center
            null+=C[take,gen.permuted(take,axis=1)].sum(axis=1)-center
        power_out.append(dict(fraction=frac,replicates=k,mean=float(scores.mean()),null_sd=float(null.std()),
                              threshold=float(np.quantile(null,1-.05/3)),power=float(np.mean(scores>np.quantile(null,1-.05/3)))))
def boundaries(book,rs):
    d=pairdata(rs)
    M=maps(d['dot'])
    gap_pages={r[1] for r in d['gap']}
    d['local']=[r for r in d['dot'] if r[1] in gap_pages]
    for name in ('gap','wrap','inside','nonrepeat','columnL','columnR','local','ring','labels','dot'):
        if book.endswith('+') and name not in ('gap','wrap','ring'):continue
        data=[r for r in d[name] if r[0]!='A']
        if not data:continue
        for rev in ([False,True] if name in ('ring','labels','gap') else [False]):
            mat=[(key,couple(g,M.get(key[0],M['-']),rev)) for key,g in stacked(data,[0,1]).items()]
            run(book+'_'+name+('_inverse' if rev else ''),mat,999 if name in ['dot','local'] else 9999)
        pairs=[(r[2][-1],r[3]) for r in data]
        for x,pre in [('y','qo'),('s','a')]:
            a=[v.startswith(pre) for u,v in pairs if u==x]
            b=[v.startswith(pre) for u,v in pairs if u!=x]
            rates.append(dict(test=book+'_'+name,left=x,right=pre,hit=sum(a),of=len(a),other_hit=sum(b),other_of=len(b)))
    if book=='ZL':
        save('gaps.tsv',[dict(quire=q,panel=p,loc=line,pos=i,left=x,right=y) for q,p,x,y,line,i in d['gap']])
        power(d,M)
def qdata(rs):
    for r in rs:
        if r.kind!='P0' or r.lang not in 'AB':continue
        for i,w in enumerate(r.words[1:-1],1):
            a,b=r.words[i-1],r.words[i+1]
            if not a or r.cuts[i-1:i+1]!=['.','.']:continue
            c=w.startswith('q')
            t=w[int(c):]
            if t.startswith(('ok','ot')):
                yield (r.q,r.p,a[-1],t[1],t,int(c),a,b,r.name,i+1,min(i,3),min(len(r.words)-i-1,3))
def qtest(book,rs):
    rows=list(qdata(rs))
    ct=Counter((x[4],x[5]) for x in rows)
    allq={q:ct-Counter((x[4],x[5]) for x in g) for (q,),g in stacked(rows,[0]).items()}
    def score(q,t):
        return np.log2((allq[q][t,1]+1)/(allq[q][t,0]+1))
    data=[r for r in rows if r[0]!='A']
    for label,indices in [('stem',[0,1,2,3]),('position',[0,1,2,3,10,11]),('leftword',[0,1,6,3]),('null',[0,1,2,3]),('alt',[0,1,2,3])]:
        groups=[]
        gen=rng(book+'qsim')
        for key,g in stacked(data,indices).items():
            f=np.array([score(x[0],x[4]) for x in g])
            z=np.array([int(x[5]) for x in g])
            if label=='null':gen.shuffle(z)
            if label=='alt':
                k=sum(z)
                z=np.zeros_like(z)
                z[np.argsort(f+gen.normal(0,3,len(f)))[:len(f)-k-1:-1] if k<len(f) else np.arange(len(f))]=1
            groups.append((key,np.outer(f,z)))
        run(book+'_q_'+label,groups,9999 if label not in ('null','alt') else 999)
    if book=='ZL':
        save('q.tsv',[dict(quire=q,panel=p,loc=l,pos=i,left=a,stem=t,qflag=c,right=b,score=score(q,t)) for q,p,e,k,t,c,a,b,l,i,*_ in data])
        save('stems.tsv',[dict(stem=t,without=ct[t,0],with_q=ct[t,1],rate=ct[t,1]/n) for t,n in Counter(x[4] for x in rows).most_common()])
if __name__=='__main__':
    results,detail,rates,power_out=[],[],[],[]
    for book in ('ZL','IT','ZL+'):
        rs=read(book[:2],book.endswith('+'))
        boundaries(book,rs)
        qtest(book,rs)
    for name,table in [('summary',results),('quires',detail),('rates',rates),('power',power_out)]:save(name+'.tsv',table)
