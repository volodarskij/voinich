"""Train on globally aligned lines. Test masked B words with exact A flanks."""
from chain import D,FILES,write
from source import read,load
from collections import defaultdict,Counter
from math import log2
import numpy as np

def rule(a,b):
    i=0
    while i<min(len(a),len(b)) and a[i]==b[i]: i+=1
    x,y=a[i:],b[i:]
    while x and y and x[-1]==y[-1]: x,y=x[:-1],y[:-1]
    assert max(len(x),len(y))==1
    return ('start' if not i else 'end' if i+len(x)==len(a) else 'inside',x,y)

def apply(w,r):
    pos,x,y=r
    for i in range(len(w)-len(x)+1):
        if w[i:i+len(x)]!=x: continue
        if ('start' if not i else 'end' if i+len(x)==len(w) else 'inside')!=pos:continue
        z=w[:i]+y+w[i+len(x):]
        if z:yield z

def run(b):
    rows={r.name:r for r in read(b) if r.kind=='P0' and r.lang in ('A','B')}
    pairs=[]
    edits=[]
    for p in load(D/f'{b}-aligned.tsv'):
        if not {p['A'],p['B']}<=rows.keys():continue
        a,c=rows[p['A']],rows[p['B']]
        if a.lang==c.lang:continue
        u,v=p['lineA'],p['lineB']
        if a.lang=='B':a,c,u,v=c,a,v,u
        pairs.append(dict(A=a.name,B=c.name,distance=p['distance'],mask=p['mask'],lineA=u,lineB=v))
        for x,y,m in zip(u.split(),v.split(),p['mask']):
            if m=='~':edits.append((a.q,c.q,rule(x,y)))
    write(D/f'{b}-AB-lines.tsv',pairs)
    counts=Counter(r for _,_,r in edits)
    write(D/f'{b}-AB-rules.tsv',[dict(position=p,A=x or '∅',B=y or '∅',count=n,
        reverse=counts[p,y,x]) for (p,x,y),n in counts.most_common()])
    ref=defaultdict(list)
    targets=[]
    for r in rows.values():
        for j in range(1,len(r.words)-1):
            l,w,h=r.words[j-1:j+2]
            if not (l and w and h and r.cuts[j-1:j+1]==['.','.']):continue
            item=(r.q,r.name+'.w'+str(j+1),w)
            if r.lang=='A':ref[l,h].append(item)
            else:targets.append((*item,l,h))
    out=[]
    for fold in sorted({t[0] for t in targets}):
        rules=Counter(r for a,c,r in edits if fold not in (a,c))
        freq=Counter()
        context=defaultdict(Counter)
        for q,_,w,l,h in targets:
            if q!=fold:
                freq[w]+=1
                for key in [(l,None),(None,h),(l,h)]: context[key][w]+=1
        total=freq.total()
        for q,loc,w,l,h in targets:
            if q!=fold:continue
            sources=[(id_,x) for aq,id_,x in ref[l,h] if aq!=fold]
            if not sources:continue
            copy=Counter(x for _,x in sources)
            mapped=Counter()
            for x,n in copy.items():
                for r,k in rules.items():
                    for y in apply(x,r):mapped[y]+=k*n
            # 5% universal fallback: geometric length, uniform bytes.
            size=len(w.encode())
            base=.95*freq[w]/total+.05*.2*.8**(size-1)*256.**(-size)
            near=sum((context[key][w]+20*base)/(context[key].total()+20)
                     for key in [(l,None),(None,h)])/2
            exact=context[l,h]
            local=(exact[w]+5*near)/(exact.total()+5)
            ident=copy[w]/copy.total()
            transfer=mapped[w]/mapped.total() if mapped else ident
            out.append(dict(fold=q,B=loc,left=l,right=h,A=' '.join(id_+'='+x for id_,x in sources),
                actual=w,copy_hit=int(w in copy),edit_hit=int(w in mapped),top=mapped.most_common(1)[0][0] if mapped else '',
                freq=base,freq_edit=.95*base+.05*transfer,local=local,copy=.95*local+.05*ident,edit=.95*local+.05*transfer))
    write(D/f'{b}-AB-test.tsv',out)
    rng=np.random.default_rng(42)
    null=np.zeros(5000,int)
    for fold in sorted({r['fold'] for r in out}):
        a=[r for r in out if r['fold']==fold]
        ids={w:i for i,w in enumerate(sorted({r[k] for r in a for k in ('actual','top')}))}
        truth=np.array([ids[r['actual']] for r in a])
        top=np.array([ids[r['top']] for r in a])
        null+=(rng.permuted(np.tile(truth,(len(null),1)),axis=1)==top).sum(1)
    print('null',null.mean(),np.quantile(null,[.025,.975]))
    stats=[]
    for q in ['ALL']+sorted({r['fold'] for r in out}):
        a=[r for r in out if q=='ALL' or r['fold']==q]
        stats.append(dict(fold=q,N=len(a),contexts=len({(r['left'],r['right']) for r in a}),
            copies=sum(r['copy_hit'] for r in a),hits=sum(r['edit_hit'] for r in a),
            top1=sum(r['actual']==r['top'] for r in a),
            **{m:round(-sum(log2(r[m]) for r in a)/len(a),5) for m in ['freq','freq_edit','local','copy','edit']}))
    write(D/f'{b}-AB-summary.tsv',stats)
    print(b,len(pairs),len(edits),stats[0])

if __name__=='__main__':
    for b in FILES:run(b)
