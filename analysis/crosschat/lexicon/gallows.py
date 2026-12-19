from lex import *
for ed in ['ZL','IT']:
    pts=[];edges=defaultdict(list)
    for r in read(ed):
        if r.kind!='P0':continue
        prev=None
        for j,w in enumerate(r.words):
            if j and r.cuts[j-1]!='.':prev=None
            s=re.findall('[ktpf]',w)
            if not w or len(s)>1 or re.search('c[ktpf]h',w):prev=None;continue
            if not s:continue
            c=s[0];g='K' if c in 'kt' else 'P'
            mask=re.sub('[ktpf]','_',w)
            i=len(pts)
            pts.append(dict(line=r.name,page=r.p,q=r.q,first=int(j==0),start=int(r.start),word=w,mask=mask,g=g,c=c,bit=int(c in 'kp')))
            if prev is not None and pts[prev]['mask']!=mask:
                edges[pts[prev]['g']+g].append((prev,i))
            prev=i
    edges['mixed']=edges['KP']+edges['PK']
    write(D/(ed+'_gallows.tsv'),[dict(line=pts[i]['line'],left=pts[i]['word'],right=pts[j]['word'],a=pts[i]['c'],b=pts[j]['c']) for i,j in edges['mixed']])
    k=np.array([p['bit'] for p in pts],np.int8)
    for strict in (False,True):
        groups=defaultdict(list)
        for i,p in enumerate(pts):groups[p['page'],p['g'],p['start'],p['first'],p['mask'] if strict else ''].append(i)
        rng=np.random.default_rng(744)
        sims=np.broadcast_to(k,(3999,len(k))).copy()
        for v in groups.values():
            if len(set(k[v]))>1:sims[:,v]=rng.permuted(sims[:,v],axis=1)
        for tag in ['KK','PP','KP','PK','mixed']:
            a,b=np.array(edges[tag]).T
            obs=sum((k[a]==k[b]).astype(int));null=(sims[:,a]==sims[:,b]).sum(1)
            p=min(1.,2*(1+min(sum(null>=obs),sum(null<=obs)))/4000)
            print(ed,strict,tag,len(a),obs,round(null.mean(),1),round((obs-null.mean())/len(a),4),p)
