from bridge import *
def test(ed):
    out=[]
    for row in read(ed):
        if row.kind!='P0' or row.lang not in ('A','B'):continue
        for i,w in enumerate(row.words):
            if not i or not w.startswith('s') or row.cuts[i-1]!='.' or not row.words[i-1]:continue
            sh=w.startswith('sh');tail=w[1+int(sh):]
            if not tail:continue
            out.append(dict(first=int(i==1),lang=row.lang,page=row.p,line=row.name,prev=row.words[i-1],tail=tail,sh=int(sh),held=int(tail not in ['or','eor','ol','eol','al'])))
    write(D/(ed+'_sh.tsv'),out)
    print(ed,Counter((r['lang'],r['sh'],r['prev'].endswith('in'))for r in out if r['tail']=='or'))
    rng=np.random.default_rng(116)
    for by in ['lang','page']:
        group=defaultdict(list)
        for r in out:
            if r['held']:group[r[by],r['tail'],r['first']].append(r)
        for cue in ('in','n','ol','dy','ey'):
            sim=np.zeros(19999);obs=0;tab=np.zeros((2,2),int);count=0
            for v in group.values():
                n=len(v);k=sum(r['sh']for r in v);a=sum(r['prev'].endswith(cue) for r in v)
                if k in (0,n) or a in (0,n):continue
                count+=1
                sim+=rng.hypergeometric(k,n-k,a,len(sim))
                for r in v:
                    hit=int(r['prev'].endswith(cue))
                    tab[hit,r['sh']]+=1
                    obs+=hit*r['sh']
            print(by,cue,count,tab.tolist(),obs,round(sim.mean(),2),(1+sum(sim>=obs))/20000)
for ed in ['ZL','IT']:test(ed)
