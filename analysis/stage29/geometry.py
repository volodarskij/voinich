from iv import B,read
import paths as p
from paths import save,stacked,couple,rng
import numpy as np, zipfile,json,itertools
from collections import Counter,defaultdict
def source():
    return zipfile.ZipFile(B/'refs/explorer.zip')
def load_page(file,page):
    return json.loads(file.read('data/v1/folio/'+page+'.json'))
def measures(data):
    z=source()
    for (q,page),items in stacked(data,[0,1]).items():
        d=load_page(z,page)
        w={a[0]:a for a in d['words']}
        l={a[0]:a for a in d['lines']}
        for t in items:
            q,page,x,y,line,j=t
            a,b=w.get(f'{line}.w{j}'),w.get(f'{line}.w{j+1}')
            if not a or not b or a[3]!=x or b[3]!=y or not l[line][4] or not l[line][4][4] or not a[2] or not b[2]:continue
            px=b[2][0]-a[2][2]
            gap=px/l[line][4][4]
            if gap<=0:continue
            yield (*t,gap,a[4]==x and b[4]==y,px,all(u[7]==['T1'] for u in [a,b]),d['grade'])
def effects(book):
    rows=read(book)
    d=p.pairdata(rows)
    M=p.maps(d['dot'])
    data=[r for r in d['gap'] if r[0]!='A']
    for tag in ('gap','wrap','ring'):
        deviations=[]
        for (q,),g in stacked([r for r in d[tag] if r[0]!='A'],[0]).items():
            value=0.
            for (page,),f in stacked(g,[1]).items():
                c=couple(f,M.get(q,M['-']))
                value+=np.trace(c)-len(c)*c.mean()
            deviations.append(value)
        r=np.array(deviations)
        qnull=np.array(list(itertools.product((-1.,1.),repeat=len(r))))@r
        signs.append(dict(edition=book,tag=tag,Q=len(r),sum=float(r.sum()),p=float((qnull>=r.sum()-1.e-8).mean())))
    if book!='ZL':return
    m=list(measures(data))
    med=float(np.median([r[6] for r in m]))
    save('widths.tsv',[dict(quire=q,panel=page,loc=line,pos=j,left=x,right=y,unit=gap,agree=agr,px=px,T1=one,grade=gr) for q,page,x,y,line,j,gap,agr,px,one,gr in m])
    print('Median',med)
    groups={'mapped':m,'narrow':[r for r in m if r[6]<=med],'wide':[r for r in m if r[6]>med],
            'T1':[r for r in m if r[9]],'ITboth':[r for r in m if r[7]],
            'no_s':[r for r in data if r[2][-1]!='s'],'no_y':[r for r in data if r[2][-1]!='y'],
            'two_long':[r for r in data if min(len(r[2]),len(r[3]))>=3],
            'one_per_line':[g[0] for g in stacked(data,[4]).values()]}
    for tag,g in groups.items():
        p.run(tag,[(key,couple(f,M[key[0]])) for key,f in stacked(g,[0,1]).items()])
    pos={(r.name,i+1):r.cuts[:i].count('<->') for r in rows for i,b in enumerate(r.cuts) if b=='<->'}
    table=defaultdict(list)
    for v in data:
        table[v[0],v[1],pos[v[4],v[5]]].append(v)
    blocks=[(k,couple(g[i:i+2],M[k[0]])) for k,g in table.items() for i in range(0,len(g)-1,2)]
    p.run('successive',blocks)
    # Within a page, compare pairing effect after conditioning on numbers of each edge.
    cts=defaultdict(float)
    used=Counter()
    exp=defaultdict(float)
    totals=[]
    for (q,panel),g in stacked(data,[0,1]).items():
        c=couple(g,M[q])
        v=c-c.mean(0)[None,:]-c.mean(1)[:,None]+c.mean()
        for t,u in zip(g,np.diag(v)):
            key=(t[2][-1],t[3][0])
            used[key]+=1
            cts[key]+=float(u)
            totals.append(dict(panel=panel,loc=t[4],left=t[2],right=t[3],contribution=float(u)))
        for a in g:
            for b in g:exp[a[2][-1],b[3][0]]+=1/len(g)
    save('influence.tsv',sorted(totals,key=lambda x:-x['contribution']))
    save('edges.tsv',[dict(previous=k[0],next=k[1],seen=used[k],expected=float(exp[k]),contribution=cts[k]) for k in sorted(used,key=lambda k:-cts[k])])
    # Same two consecutive units, normal word splits vs planned gaps.
    for tag,g in [('dot',d['dot']),('gap',d['gap']),('wrap',d['wrap'])]:
        counts=Counter(w for r in rows if r.kind=='P0' for w in r.words if w)
        subset=[r for r in g if r[0]!='A']
        keep=[(r[4],r[2],r[3],counts[r[2]+r[3]]) for r in subset if counts[r[2]+r[3]]]
        if tag=='gap':
            save('joins.tsv',[dict(loc=l,left=a,right=b,rejoined_n=n) for l,a,b,n in keep])
        print(tag,'joined',len(keep),'/',len(subset))
def refit():
    allrows=list(p.qdata(read()))
    # Under permutation, q labels in A are fixed, as are all stem totals.
    allrows.sort(key=lambda x:x[:4])
    qs,ts=map(sorted,({r[0] for r in allrows},{r[4] for r in allrows}))
    K=len(ts)
    idx=np.array([qs.index(r[0])*K+ts.index(r[4]) for r in allrows])
    v=np.array([r[5] for r in allrows])
    cells=len(qs)*K
    groups=stacked(allrows,[0,1,2,3])
    avg=np.concatenate([np.full(len(g),np.mean([r[5] for r in g])) for g in groups.values()])
    test=np.array([r[0]!='A' for r in allrows])
    def counts(a):return np.bincount(idx,weights=a,minlength=cells).reshape(-1,K)
    def remove_q(c):return c.sum(axis=0)-c
    total=remove_q(counts(np.ones_like(v)))
    def statistic(a):
        yes=remove_q(counts(a))
        llr=np.log2((yes+1)/(total-yes+1))
        return float((llr*counts((a-avg)*test)).sum())
    obs=statistic(v)
    r=rng('retrain')
    sims=[]
    for block in range(50):
        z=np.broadcast_to(v,(100,len(v))).copy()
        st=0
        for k,g in groups.items():
            n=len(g)
            if k[0]!='A' and n>1:
                z[:,st:st+n]=r.permuted(z[:,st:st+n],axis=1)
            st+=n
        sims.extend(map(statistic,z))
    assert abs(obs-58.4698732)<1.e-5
    save('refit.tsv',[dict(observed=obs,null=float(np.mean(sims)),sd=float(np.std(sims)),n=len(sims),p=float((1+(np.asarray(sims)>=obs-1e-7).sum())/(len(sims)+1)))])
def cyclic():
    for book in ['ZL','IT']:
        rows=read(book)
        M=p.maps(p.pairdata(rows)['dot'])
        outlines=[]
        for r in rows:
            if r.kind=='Cc':
                outlines.append((r,[(w,w) for w in r.words]))
            if r.kind=='Lz':
                if r.marker!='&' or outlines[-1][0].kind!='Lz' or outlines[-1][0].p!=r.p:outlines.append((r,[]))
                outlines[-1][1].append((r.words[0],r.words[-1]))
        for r,s in outlines:
            n=len(s)
            if n<8:continue
            m=M.get(r.q,M['-'])
            # Keep the same undirected pairs for both directions, including the closure.
            valid=[i for i in range(n) if all(s[i]+s[i-1])]
            if not valid:continue
            def grid(i,j):return m[ord(s[i][1][-1])-97,ord(s[j][0][0])-97]
            def score(i,j):
                a,b=ord(s[i][1][-1])-97,ord(s[j][0][0])-97
                freq=2**m
                return grid(i,j)+np.log2(freq.sum()/freq[a].sum()/freq[:,b].sum())
            v=sum(score(i-1,i)-score(i,i-1) for i in valid)
            scores={i:score(i-1,i) for i in valid}
            best=min(scores,key=scores.get)
            rank=sum(z<scores[0]-1.e-8 for z in scores.values())+1 if 0 in scores else '-'
            worst=sum(z<=scores[0]+1.e-8 for z in scores.values()) if 0 in scores else '-'
            cyclic_rows.append(dict(edition=book,q=r.q,loc=r.name,kind=r.kind,section=r.ill,N=n,ok=len(valid),forward_adv=float(v),
                                    vote=.5 if abs(v)<1e-8 else int(v>0),start_rank_low=rank,start_rank_high=worst,proposed=best+1,
                                    left=s[best-1][1],right=s[best][0]))
    save('cycles.tsv',cyclic_rows)
    for k,g in stacked([tuple(r.values()) for r in cyclic_rows],[0,3]).items():
        z=[(r[9]+r[10])/2 for r in g if r[9]!='-']
        print('cycles',k,sum(r[8] for r in g),len(g),'seam top1/',sum(i==1 for i in z),len(z))
if __name__=='__main__':
    p.results,p.detail,signs,cyclic_rows=[],[],[],[]
    for b in ('ZL','IT'):effects(b)
    save('robust.tsv',p.results)
    save('signs.tsv',signs)
    cyclic()
    refit()
