from lex import *
from scipy.stats import poisson_binom
from rings import gap
records=[]
for p in sorted({r.p for r in read('ZL')if r.kind=='Cc'}|{'fRos'}):
    f=fol(p)
    if not f:continue
    glyphs=defaultdict(list);lines=defaultdict(list)
    for g in f['glyphs']:glyphs[g[0]].append(g)
    for i,w in enumerate(f['words']):
        if f['lines'][w[1]][1]=='C':lines[w[0].split('.w')[0]].append((w,glyphs[i]))
    for l,v in lines.items():
        if len(v)<4:continue
        row=[]
        for j,(w,g) in enumerate(v):
            u,h=v[(j+1)%len(v)]
            if not g or not h or not g[-1][2] or not h[0][2]:continue
            a,b=gap(g[-1][2],h[0][2])
            row.append(dict(p=p,line=l,w=w[3],u=u[3],id=w[0],n=len(v),m=int(g[-1][1]=='m' and len(g)>1),pf=int(h[0][1] in ('p','f')),wrap=int(j==len(v)-1),dist=round(a,2),box=round(b,2)))
        for t in row:t['complete']=int(len(v)==len(row))
        records.extend(row)
write(D/'seam.tsv',records)
for complete in [False,True]:
    for k in ['dist','box']:
        G=defaultdict(list)
        for t in records:
            if complete and not t['complete']:continue
            G[t['line']].append(t)
        for cue in ['m','pf','wrap']:
            probs=[];correct=[];wins=[];eligible=0
            for line,v in G.items():
                if len(v)<4:continue
                eligible+=1
                n=sum(t[cue] for t in v)
                if n==0:continue
                best=max(v,key=lambda r:r[k])
                if best[cue]:wins.append(line)
                probs.append(n/len(v));correct.append(best[cue]/n)
            print(complete,k,cue,eligible,len(probs),len(wins),round(sum(probs),3),round(poisson_binom.sf(len(wins)-1,np.array(probs)),5),round(np.mean(correct),3),wins if cue=='m'else '')
