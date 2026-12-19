from pathlib import Path
import numpy as np,csv,math,re
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
def read(n):
    with (D.parent/(n+'.tsv')).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def save(n,h,r):
    with (D/(n+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t');out.writerow(h.split());out.writerows(r)
A,B='f113v','f114r'
def matched(left,right,key):
    dist=np.ones(1);m=hits=0;counts=np.zeros(4,int)
    for k in set(map(key,left))&set(map(key,right)):
        x=[int(r['bit']) for r in left if key(r)==k];y=[int(r['bit']) for r in right if key(r)==k]
        a,b=len(x),len(y);u=sum(x+y);v=sum(y)
        counts+=[sum(x),a,v,b]
        if u==0 or u==a+b:continue
        probs=[math.comb(b,j)*math.comb(a,u-j)/math.comb(a+b,u) if 0<=u-j<=a else 0 for j in range(b+1)]
        dist=np.convolve(dist,probs);hits+=v;m+=1
    return [*counts,m,round(min(1,2*min(sum(dist[:hits+1]),sum(dist[hits:]))),8)]
def ll(x,n):
    return x*np.log(np.maximum(x,1)/n)+(n-x)*np.log(np.maximum(n-x,1)/n)
def scan(bits,cuts):
    n=bits.shape[1];s=bits.sum(1,keepdims=True)
    t=bits.cumsum(1)[:,cuts-1]
    return (ll(t,cuts)+ll(s-t,n-cuts)-ll(s,n))/np.log(2)
def split(s):
    if s['page']==A:return '113v'
    return 'upper' if int(s['line'])<=22 else 'lower'
R=[];M=[];C=[];L=[];P=[];W=[];J=[]
for book in ('ZL','IT'):
    rng=np.random.default_rng(80)
    rows=read('modifiers/'+book);base=read('recurrence/'+book)
    for r,b in zip(rows,base):
        assert all(r[k]==b[k] for k in ('page','line','word','kind','bit'))
        r['p']=float(b['base']);r['line']=int(r['line'])
    rows=[r for r in rows if r['quire']=='T']
    lines=[g for g in read('grid16/'+book) if g['page'] in (A,B)]
    stars={r['loc']:r['fill'] for r in read('stage29/images/lines_scored') if r['book']==book and r['map']=='row'}
    for g in lines:
        page=g['page'];i=int(g['line']);t=[r for r in rows if r['page']==page and r['line']==i]
        bits=[''.join(r['bit'] for r in t if r['kind']==k) for k in 'DQ']
        L.append([book,page,i,stars[page+'.'+str(i)],g['linked'],*bits,g['words']])
    for name,pages,lo,hi in [('113v',[A],1,49),('114r',[B],1,45),('upper',[B],1,22),('lower',[B],23,45),('middle',[B],23,38),('end',[B],39,45)]:
        words=[w for g in lines if g['page'] in pages and lo<=int(g['line'])<=hi for w in g['words'].split() if w!='?']
        R0=[r for r in rows if r['page'] in pages and lo<=r['line']<=hi]
        W.append([book,name,len(words),sum(map(len,words)),sum(w.startswith('da') for w in words),sum(w.startswith('a') for w in words),sum('da' in w[1:] for w in words),sum(w=='daiin' for w in words),sum(w=='aiin' for w in words),sum(w.endswith('daiin') and w!='daiin' for w in words)])
        for k in 'DQ':
            s=[r for r in R0 if r['kind']==k]
            R.append([book,name,k,len(s),sum(int(r['bit']) for r in s),round(np.mean([int(r['bit']) for r in s]),5),round(sum(r['p'] for r in s),3),''.join(r['bit'] for r in s)])
    for k in 'DQ':
        t=[r for r in rows if r['kind']==k];pages=list(dict.fromkeys(r['page'] for r in t))
        by={p:[r for r in t if r['page']==p] for p in pages}
        for u,v in zip(pages,pages[1:]):
            a,b=by[u],by[v]
            def rate(t):return np.mean([int(r['bit']) for r in t])
            J.append([book,k,u,v,rate(a),rate(b),rate(b)-rate(a),np.mean([int(r['bit'])-r['p'] for r in b])-np.mean([int(r['bit'])-r['p'] for r in a])])
        for name,a,b in [('sides',by[A],by[B]),('within',[r for r in by[B] if r['line']<=22],[r for r in by[B] if r['line']>22])]:
            for typ,fn in [('last',lambda r:r['left'][-1]),('base',lambda r:r['base']),('both',lambda r:(r['left'][-1],r['base'])),('exact',lambda r:(r['left'],r['base']))]:
                M.append([book,k,name,typ,*matched(a,b,fn)])
        maxnull=np.zeros(5000);results=[]
        for page,s in by.items():
            n=len(s);y=np.array([int(r['bit']) for r in s])
            cuts=np.array([i for i in range(8,n-7) if s[i-1]['line']!=s[i]['line']])
            if not len(cuts):continue
            bits=np.tile(y,(5000,1));bits[1:]=rng.permuted(bits[1:],axis=1)
            vals=scan(bits,cuts);mx=vals.max(1);maxnull=np.maximum(maxnull,mx)
            i=cuts[vals[0].argmax()]
            results.append([book,k,page,n,s[i-1]['line'],s[i]['line'],i,y[:i].sum(),n-i,y[i:].sum(),mx[0],np.mean(mx>=mx[0]-1e-9)])
        for v in results:C.append(v+[np.mean(maxnull>=v[-2]-1e-9)])
    for page in [A,B]:
        spans=[g for g in lines if g['page']==page]
        starts=[int(g['line']) for g in spans if g['linked']=='0']+[int(spans[-1]['line'])+1]
        for lo,hi in zip(starts,starts[1:]):
            s=[r for r in rows if r['page']==page and lo<=r['line']<hi]
            P.append([book,page,lo,hi-1,stars[page+'.'+str(lo)],*[''.join(r['bit'] for r in s if r['kind']==k)for k in 'DQ']])
save('ranges','book region type n inserted rate expected bits',R)
save('lexicon','book region words chars startsDA startsA innerDA daiin aiin longerDaiin',W)
save('matched','book type contrast match left1 leftN right1 rightN variableStrata pTwo',M)
save('lines','book page line fill linked D Q text',L)
save('breaks','book type page n before after n1 ones1 n2 ones2 gainBits pPage pQuire',C)
save('jumps','book type from to before after delta residualDelta',J)
save('blocks','book page start stop star D Q',P)
