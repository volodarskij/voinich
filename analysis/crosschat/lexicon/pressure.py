from lex import *
for ed,ix in [('ZL',3),('IT',4)]:
    by=defaultdict(list);out=[]
    for r in read(ed):
        if r.kind=='P0' and len(r.words)>=3 and all(r.words[-3:]) and r.cuts[-2:]==['.','.']:by[r.p].append(r)
    for p,rows in by.items():
        f=fol(p);lines=defaultdict(list);glyphs=defaultdict(list)
        for g in f['glyphs']:glyphs[g[0]].append(g)
        for i,w in enumerate(f['words']):lines[w[0].split('.w')[0]].append((i,w))
        for r in rows:
            v=lines[r.name][-3:]
            if [w[ix] for i,w in v]!=r.words[-3:] or not all(w[2] for i,w in v):continue
            (h,u),(i,w),(j,z)=v
            gs=glyphs[i]
            if len(gs)<2 or not all(g[2]for g in gs):continue
            gaps=[b[2][0]-a[2][2] for a,b in zip(gs,gs[1:])]
            out.append(dict(p=p,line=r.name,pre=w[ix],word=z[ix],m=int(z[ix].endswith('m')),end=int(r.end),width=w[2][2]-w[2][0],inner=np.mean(gaps),before=w[2][0]-u[2][2],after=z[2][0]-w[2][2],room=(f['width']-w[2][2])/f['width']))
    write(D/(ed+'_pressure.tsv'),out)
    for restrict in [False,True]:
        g=defaultdict(list)
        for t in out:
            if restrict and t['end']:continue
            g[t['p'],t['pre']].append(t)
        cells=[v for v in g.values()if len(set(t['m'] for t in v))==2]
        print(ed,restrict,len(out),len(cells),len({v[0]['p']for v in cells}))
        rng=np.random.default_rng(42)
        for key in ['width','inner','before','after','room']:
            values=[]
            for v in cells:
                a=np.array([t[key]for t in v]);sel=np.array([bool(t['m'])for t in v]);k=sel.sum()
                h=rng.permuted(np.broadcast_to(a,(9999,len(v))),axis=1)
                values.append(np.r_[a[sel].mean()-a[~sel].mean(),h[:,:k].mean(1)-h[:,k:].mean(1)])
            z=np.mean(values,axis=0)
            print(key,round(z[0],5),np.round(np.quantile(z[1:],[.025,.975]),5),np.mean(z<=z[0]+1e-10))
