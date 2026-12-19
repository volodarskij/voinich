from lex import *
for ed in ['ZL','IT']:
    c=defaultdict(Counter);g=defaultdict(lambda:defaultdict(Counter));records=[]
    for r in read(ed):
        if r.kind!='P0' or r.lang not in ('A','B'):continue
        for w in r.words:
            m=re.fullmatch('(ol|ch)([kd])(.+)',w)
            if not m:continue
            x,z,y=m.groups()
            orig=y in ('ain','aiin','al','ar')
            c[x,y][r.lang,z]+=1
            g[orig,r.lang,r.p][x][z]+=1
            records.append(dict(line=r.name,lang=r.lang,hand=r.hand,x=x,z=z,y=y,original=orig))
    write(D/(ed+'_context.tsv'),records)
    for x in ('ol','ch'):
        diffs=[]
        for (u,y),a in sorted(c.items()):
            if u!=x or y in ('ain','aiin','al','ar'):continue
            d,k,b,h=[a[l,z] for l in 'AB' for z in 'dk']
            if (d+k)*(b+h):
                diffs.append(h/(b+h)-k/(d+k))
                print(ed,x,y,d,k,b,h)
        print('avg',x,len(diffs),np.mean(diffs) if diffs else None)
    for orig in (True,False):
        for l in ('A','B'):
            a=[]
            for (o,lang,p),v in g.items():
                if o!=orig or lang!=l or len(v)<2:continue
                a.append((p,v['ol']['k']/sum(v['ol'].values())-v['ch']['k']/sum(v['ch'].values())))
            print(ed,orig,l,len(a),Counter(np.sign(t) for p,t in a),round(np.mean([t for p,t in a]),3) if a else None)
