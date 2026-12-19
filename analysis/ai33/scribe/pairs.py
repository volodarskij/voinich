from collections import Counter,defaultdict
from itertools import combinations
import re
import numpy as np
from prepare import read,hide,near,HERE
from score import tsv,flip

def run(edition):
    f=HERE/edition
    all_pairs=[]
    for t,name in enumerate(['kt','prefix']):
        pool=defaultdict(dict)
        prev=None
        for r in read(edition):
            if r.kind!='P0': continue
            if r.p!=prev:history=Counter()
            prev=r.p
            for i in range(1,len(r.words)-1):
                obs=hide(r.words[i],t)
                if not obs or r.cuts[i-1:i+1]!=['.','.']:continue
                s,y=obs
                key=(r.q,r.hand,r.lang,r.ill,s)
                if r.p in pool[key]:continue
                others=Counter()
                for (u,v),freq in history.items():
                    if u!=s and not near(s,u):others[v]+=freq
                if others.total()>=8:
                    pool[key][r.p]=(r.name+'.w'+str(i+1),y,r.words[i],others)
            for w in r.words:
                obs=hide(w,t)
                if obs:history[obs]+=1
        rows=[]
        for (q,h,l,ill,s),sites in pool.items():
            for (p,(i,y,w,a)),(z,(j,v,u,b)) in combinations(sites.items(),2):
                if re.match(r'^f[0-9]+',p)[0]==re.match(r'^f[0-9]+',z)[0] or y==v:continue
                d=(a[y]+1)*(b[v]+1)-(b[y]+1)*(a[v]+1)
                rows.append(dict(task=name,q=q,hand=h,lang=l,ill=ill,mask=s,first=i,second=j,
                         first_word=w,second_word=u,a1=a[y],a2=a[v],b1=b[y],b2=b[v],score=.5 if d==0 else float(d>0)))
        arr=np.array([r['score'] for r in rows])
        q=np.array([r['q'] for r in rows])
        print(edition,name,len(rows),Counter(arr),arr.mean(),flip(arr-.5,q))
        print({k:(int((q==k).sum()),round(float(arr[q==k].mean()),3)) for k in sorted(set(q))})
        all_pairs+=rows
    tsv(f/'pairs.tsv',all_pairs)
if __name__=='__main__':
    for edition in ('ZL','IT'):run(edition)
