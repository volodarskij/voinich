"""Fixed-context tests: does the path above the word help choose its prefix?"""
from matched import *
def sample(d,tables,network):
    p=d['folio'];lines,G=index(d);W=d['words'];L=d['lines']
    P=lineprofiles(d); stats,gaps=tables[d['quire']]
    if not P:return
    heights={}
    if p in network:
        heights={i:(z[:,0],z[:,1]) for i,z in zip(P,network[p])}
    for i,inds in lines.items():
        if i not in P or not L[i][2]:continue
        h=P[i][5]
        for j,k in enumerate(inds[1:-1],1):
            word=W[k]; s=word[3]
            if not good(s) or s!=word[4] or not G[k] or not all(g[2] and g[3]=='T1' for g in G[k]):continue
            if ''.join(g[1] for g in G[k])!=s:continue
            sign=[g for g in G[k] if g[1] in ('k','t')]
            m=re.match('^(q?)(o([kt]).*)$',s)
            x=G[k][0][2][0]
            prev=G[inds[j-1]]
            if not prev or not prev[-1][2] or prev[-1][3]!='T1':continue
            start=prev[-1][2][2]
            if not 0<=x-start<=3*h:continue
            for above in [True,False]:
                ni=i-1 if above else i+1
                if ni not in P or L[i][2]!=L[ni][2]:continue
                neigh=P[ni];which=1 if above else 2
                def get(z,r):
                    l=ceil((z-r)/5); u=ceil((z+r)/5)
                    if l<0 or u>len(neigh[0]) or u<=l or not neigh[0][l:u].all():return
                    t=neigh[which][l:u].mean()
                    v=heights[ni][which-1][l:u].mean() if ni in heights else np.nan
                    return np.array([t,v])
                def item(test,delta,key,has):
                    return dict(test=test,p=p,sheet=d['bifolio'],q=d['quire'],word=word[0],text=s,
                            key=key,has=has,box=delta[0],core=delta[1],x=x,h=h,above=int(above))
                if m:
                    has=int(bool(m[1])); key=m[2]; before=stats['q'][0]+gaps[0]
                    if above:
                        for code,origin in [('D1',x),('D2',start+h*gaps[1])]:
                            z=origin+(stats['o'][0]+gaps[0]+stats[m[3]][0]/2)*h
                            a=get(z,h);b=get(z+h*before,h)
                            if a is not None and b is not None:yield item(code,a-b,key,has)
                    else:
                        w=stats['q'][0]*h*.5
                        a=get(x+w,w)
                        if a is not None:yield item('D3',-a,key,has)
                if len(sign)==1:
                    z=point(sign[0][2])[0]
                    a,b,c=[get(z+h*shift,h) for shift in [-1,0,1]]
                    if all(v is not None for v in [a,b,c]):
                        yield item('D4' if above else 'D4below',(a+c)*.5-b,s,0)

def run(rows,channel,scope):
    groups=defaultdict(lambda:[[],[]])
    for r in rows:
        if not np.isfinite(r[channel]):continue
        if scope=='outside T' and r['q']=='T' or scope=='T' and r['q']!='T':continue
        groups[r['test'],r['p'],r['key'],r['sheet']][r['has']].append(r[channel])
    cells=[]
    for (tag,p,w,s),(a,b) in groups.items():
        if tag.startswith('D4'):weight=len(a);val=np.mean(a)
        else:
            if not a or not b:continue
            weight=len(a)*len(b)/(len(a)+len(b));val=np.mean(b)-np.mean(a)
        cells.append(dict(test=tag,p=p,key=w,sheet=s,n0=len(a),n1=len(b),weight=weight,score=val))
    answers=[]
    for tag in ['D1','D2','D3','D4','D4below']:
        sel=[r for r in cells if r['test']==tag]
        if not sel:continue
        z=sum(r['weight'] for r in sel)
        n=sum(r['n0']+r['n1']for r in sel)
        t=Counter()
        for row in sel:t[row['sheet']]+=row['weight']*row['score']/z
        a=sign(tag,t.values(),65364,num=99999,n=n)
        answers.append(dict(**a,channel=channel,scope=scope,groups=len(sel),sheets=len(t),positive=sum(v>0 for v in t.values())))
    if scope=='all' and channel=='box':save(B/'dodge_groups.tsv',cells)
    return answers

if __name__=='__main__':
    tables=from_table()
    with np.load(B/'core_predictions.npz')as f:net=dict(f)
    rows=[row for d in pages()for row in sample(d,tables,net)]
    save(B/'dodge_rows.tsv',rows)
    result=[r for scope in ['all','outside T','T'] for ch in ['box','core']for r in run(rows,ch,scope)]
    save(B/'dodge.tsv',result)
    print(result[:5])
