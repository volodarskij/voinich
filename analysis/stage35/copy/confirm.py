"""Reproduce the registered tests. Run python3 confirm.py --test in this directory."""
from exact import *
import argparse

def boxes(r,cache):
    if r.p not in cache:
        d=fol(r.p)
        page={l[0]:(l[4][4] if l[4] else None,[]) for l in d['lines']}
        for w in d['words']:page[d['lines'][w[1]][0]][1].append((w[3],w[8][0] if w[8] else None))
        cache[r.p]=page
    height,arr=cache[r.p].get(r.name,(None,[]))
    if not height or len(arr)!=len(r.words) or not all(not w or a[0]==w for a,w in zip(arr,r.words)):return [None]*len(r.words),0
    return [a[1] for a in arr],height

def network(rows,geometry=False,finer=False):
    obs=[];bifs=[];edges=[];right=[];right2=[];left=[];prev=[];prior=None;cache={}
    for r in rows:
        xs,height=boxes(r,cache) if geometry else ([None]*len(r.words),0)
        ids=[]
        for i,w in enumerate(r.words):
            f,s=parse(w)
            if s<0:ids.append(-1);continue
            k='end' if i==len(r.words)-1 else 'first' if i==0 else 'inside'
            if finer:
                if k=='inside':k='penult' if i==len(r.words)-2 else 'second' if i==1 else ('left' if i<len(r.words)/2 else 'right')
                k=(k,r.end if k=='end' else False)
            j=len(obs)
            obs.append((r.p,k,f,s));bifs.append(fol(r.p)['bifolio'])
            right.append(r.words[i+1][:1] if i<len(r.cuts) and r.cuts[i]=='.' else '')
            right2.append(r.words[i+2][:1] if r.cuts[i:i+2]==['.','.'] else '')
            ok=i and r.cuts[i-1]=='.'
            left.append(r.words[i-1][-1:] if ok else '')
            prev.append(ids[i-1] if ok else -1)
            for delta in range(1,min(4,i)+1):
                if r.cuts[i-delta]!='.':break
                if ids[i-delta]>=0:edges.append(('L'+str(delta),ids[i-delta],j))
            if prior and crosses(prior,r):
                for dx in (-1,0,1):
                    h=len(old_ids)-len(r.words)+i+dx
                    if 0<=h<len(old_ids) and old_ids[h]>=0:edges.append(('D' if dx else 'R',old_ids[h],j))
                if xs[i] is not None and None not in oldxs:
                    h=min(range(len(oldxs)),key=lambda a:abs(oldxs[a]-xs[i]))
                    if abs(oldxs[h]-xs[i])<=5*height and old_ids[h]>=0:edges.append(('X',old_ids[h],j))
            ids.append(j)
        prior=r; oldxs=xs;old_ids=ids
    return obs,np.array(bifs),edges,np.array(right),np.array(right2),np.array(left),np.array(prev)

def summarize(name,scores,bif,groups):
    t=scores.sum(axis=1); null=t[1:]
    # Use the first integer that rejects on a fresh count under the plus-one rule.
    critical=sorted(null,reverse=True)[int(ALPHA*len(t))-1]+1
    gap=int(critical-np.quantile(null,.2,method='inverted_cdf'))
    expected=scores[1:].mean(axis=0)
    contributions=scores[0]-expected
    for b in sorted(set(bif)):
        ix=bif==b
        groups.append(dict(test=name,bifolio=b,n=int(ix.sum()),observed=int(scores[0,ix].sum()),expected=expected[ix].sum(),excess=contributions[ix].sum()))
    return dict(test=name,N=len(bif),observed=t[0],expected=null.mean(),sd=null.std(),
                p=(1+np.sum(null>=t[0]))/len(t),critical=critical,shift80=gap)

def simulate(rows,geometry,n,seed,finer=False):
    obs,bifs,edges,h,h2,l,prev=network(rows,geometry,finer)
    Y=perm(obs,lambda p,k,f,s:(p,k,f),seed,n)
    f=np.array([i[2] for i in obs]); end=np.array([(i[1][0] if finer else i[1])=='end' for i in obs])
    d=f=='d'
    dist,I,J=map(np.array,zip(*edges))
    out=[];groups=[]
    for typ in ['L1','L2','L3','L4','X','D','R']:
        if typ=='X' and not geometry:continue
        ix=(dist==typ)&(f[I]!=f[J])
        a,b=I[ix],J[ix]
        eq=(Y[:,a]==Y[:,b])
        title={'L2':'1.L2','X':'2.X'}.get(typ,typ)
        out.append(summarize(title,eq,bifs[b],groups))
        for kind,subset in [('d',d[b]),('end',end[b]),('end-d',d[b]&end[b])]:
            out.append(summarize(typ+'-'+kind,eq[:,subset],bifs[b[subset]],groups))
        if typ in ('L1','L2','X'):
            ix=(dist==typ)&(f[I]==f[J])
            out.append(summarize(typ+'-whole',Y[:,I[ix]]==Y[:,J[ix]],bifs[J[ix]],groups))
    for title,ix in [('4.d-r-a',d&(h=='a')),('non-d-r-a',~d&(h=='a')),('d-r-a2',d&(h2=='a')),('all-r-a2',h2=='a'),('d-r-other',d&(h!='')&(h!='a'))]:
        y=Y[:,ix]
        out.append(summarize(title,(y==1)|(y==5),bifs[ix],groups))
        if title=='4.d-r-a':out.append(summarize('d-ar-a',y==1,bifs[ix],groups))
    for title,ix in [('5.n-d-other',d&(l!='')),('n-general-other',(~d)&(l!='')),('end-n-d-other',d&end&(l!=''))]:
        left=np.broadcast_to(l[ix]=='n',(n+1,ix.sum())).copy()
        ids=prev[ix];active=ids>=0
        y=Y[:,ids[active]]
        left[:,active]=(y==2)|(y==3)
        out.append(summarize(title,left&(Y[:,ix]!=2),bifs[ix],groups))
        out.append(summarize(title+'-aiin',left&(Y[:,ix]==2),bifs[ix],groups))
    print('forms',len(obs),'d',Counter(S[s] for p,k,f,s in obs if f=='d'),'end-d',Counter(S[s] for p,k,f,s in obs if f=='d' and (k[0] if finer else k)=='end'))
    return out,groups

def main(test):
    prefix='test' if test else 'pilot'
    for label,book,join,finer in [('zl','ZL',False,False),('fine','ZL',False,True),('join','ZL',True,False),('it','IT',False,False)]:
        rows=data(not test,book,join)
        print(prefix,label,len(rows),len(set(r.p for r in rows)),len(set(fol(r.p)['bifolio'] for r in rows)),flush=True)
        geometry=book=='ZL' and not join
        seed=35121+int(test)
        out,g=simulate(rows,geometry,9999 if test else 999,seed,finer)
        stem=prefix+'-'+label
        write(stem+'-perm.tsv',out)
        write(stem+'-groups.tsv',g)
        if not finer:write(stem+'-exact.tsv',all_exact(rows))
        if not test:break
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--test',action='store_true')
    main(parser.parse_args().test)
