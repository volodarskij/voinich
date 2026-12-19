from lex import *
from scipy.stats import binomtest
for ed,ix in [('ZL',3),('IT',4)]:
    by=defaultdict(list);out=[]
    for r in read(ed):
        if r.kind=='P0':by[r.p].append(r)
    for p,lines in by.items():
        f=fol(p);rows={r.name:r for r in lines}
        groups=defaultdict(list)
        for w in f['words']:
            l=w[0].split('.w')[0]
            if l in rows:groups[l].append(w)
        for line,v in groups.items():
            r=rows[line]
            for j,w in enumerate(v):
                if not w[2] or not w[ix] or w[ix] not in r.words:continue
                m=re.fullmatch('([a-z]*a)(m|r|l|in|iin)',w[ix])
                if not m:continue
                out.append(dict(p=p,line=line,word=w[ix],stem=m[1],suffix=m[2],last=int(j+1==len(v)),width=w[2][2]-w[2][0],x=w[2][0]/f['width']))
    write(D/(ed+'_amwidth.tsv'),out)
    g=defaultdict(list)
    for t in out:g[t['p'],t['stem'],t['suffix'],t['last']].append(t)
    for last in [1,0]:
        for suffix in ['r','l','in','iin']:
            values=[]
            for (p,s,z,e),v in list(g.items()):
                if z!='m' or e!=1 or not g.get((p,s,suffix,last)):continue
                b=g[p,s,suffix,last]
                values.append([np.mean([t['width']for t in v])/np.mean([t['width']for t in b]),np.mean([t['x']for t in v])-np.mean([t['x']for t in b])])
            if not values:continue
            u,x=np.array(values).T
            print(ed,last,suffix,len(u),np.round(np.median(u),3),sum(u<1),sum(u>1),round(binomtest(sum(u<1),sum(u!=1)).pvalue,5),round(np.median(x),4))
