from lex import *
from scipy.stats import rankdata,poisson_binom
from iv import FILES
def rosettes():
    groups=defaultdict(list)
    for s in FILES['ZL'].read_text().splitlines():
        m=re.match(r'^<(fRos\.\d+),.(..)>(.*)',s)
        if not m:continue
        line,kind,t=m.groups()
        if kind[0] not in 'LRC':continue
        t=re.sub('<![^>]*>|<[%$]>|<@H=[^>]+>','',t).strip()
        t=re.sub(r'\[[^\]]*\]','?',t).replace('{','').replace('}','')
        a=re.split(r'<->|<~>|[.,]|\s+',t.strip('., '))
        w=[x for x in a if re.fullmatch('[oeaydiklrtnqshcpfmg]{2,}',x)]
        if len(w)<2 or w[-1]!=a[-1]:continue
        for g in [kind[0],'all']:groups[g].append((line,w))
    for k,v in groups.items():
        obs=sum(w[-1].endswith('m')for _,w in v);p=np.array([sum(x.endswith('m')for x in w)/len(w)for _,w in v])
        print('Ros',k,len(v),obs,round(p.sum(),4),poisson_binom.sf(obs-1,p),[(l,w[-1])for l,w in v if w[-1].endswith('m')])
def gap(a,b):
    x,y,u,v=a;z,h,s,t=b
    return np.hypot((x+u-z-s)/2,(y+v-h-t)/2)-(min(u-x,v-y)+min(s-z,t-h))/2,np.hypot(max(0,z-u,x-s),max(0,h-v,y-t))
def geometry():
    records=[]
    for p in sorted({r.p for r in read('ZL')if r.kind=='Cc'}|{'fRos'}):
        f=fol(p)
        if not f:continue
        gs=defaultdict(list);lines=defaultdict(list)
        for g in f['glyphs']:gs[g[0]].append(g)
        for i,w in enumerate(f['words']):
            if f['lines'][w[1]][1]=='C':lines[w[0].split('.w')[0]].append((w,gs[i]))
        for line,v in lines.items():
            if len(v)<4:continue
            for j,(w,g) in enumerate(v):
                prev=v[j-1][1];nxt=v[(j+1)%len(v)][1]
                if not g or not prev or not nxt or not re.fullmatch('[oeaydiklrtnqshcpfmg]{2,}',w[3] or ''):continue
                if not all(x[2] for x in (prev[-1],g[0],g[-1],nxt[0])):continue
                after,box=gap(g[-1][2],nxt[0][2]);before,_=gap(prev[-1][2],g[0][2])
                records.append(dict(line=line,word=w[3],id=w[0],m=int(w[3].endswith('m')),first=int(j==0),last=int(j+1==len(v)),after=round(after,2),box=round(box,2),before=round(before,2)))
    write(D/'ring_gaps.tsv',records)
    for incl in [False,True]:
        for key in ['after','box','before']:
            groups=defaultdict(list)
            for r in records:
                if r['line'].startswith('fRos') or (not incl and (r['first'] if key=='before' else r['last'])):continue
                groups[r['line']].append(r)
            rng=np.random.default_rng(515);sim=np.zeros(19999);total=0;obs=0;ng=0
            for a in groups.values():
                k=sum(r['m']for r in a)
                if not 0<k<len(a):continue
                ranks=(rankdata([r[key]for r in a])-1)/(len(a)-1)
                obs+=sum(v*r['m'] for v,r in zip(ranks,a));total+=k;ng+=1
                sim+=rng.permuted(np.broadcast_to(ranks,(len(sim),len(a))),axis=1)[:,:k].sum(1)
            print(incl,key,ng,total,round(obs/total,4),(1+sum(sim>=obs-1e-10))/20000)
if __name__=='__main__':rosettes();geometry()
