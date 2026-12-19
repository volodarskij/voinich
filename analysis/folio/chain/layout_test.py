from layout_scan import *
from line_seed import ids
from paragraph import sequence,paragraphs

def model(data,f,threshold,controls):
    # Fixed effects removed by cyclic projections.
    groups=['page','form']+(['glyph'] if controls in ('glyph','no_space') else [])
    categories=[ids(r[k] for r in data) for k in groups]
    cols=['opening']+(['large','height','gap','space','length','last','position'] if controls!='base' else [])
    if controls=="no_space":cols.remove("space")
    x=np.array([[r['z']]+[int(r['height']>=threshold) if k=='large' else r[k] for k in cols] for r in data],float)
    for it in range(500):
        old=x.copy()
        for g in categories:
            n=np.bincount(g)
            for col in x.T:col-=(np.bincount(g,col)/n)[g]
        if np.max(abs(old-x))<1e-8:break
    y=x[:,0];X=x[:,1:]
    inverse=np.linalg.pinv(X.T@X)
    beta=inverse@(X.T@y)
    error=y-X@beta
    score=np.array([np.bincount(categories[0],error*col) for col in X.T]).T
    se=np.sqrt(((score@inverse)**2).sum(0)*len(score)/(len(score)-1))
    return [dict(family=f,model=controls,cut=threshold,N=len(x),pages=len(score),term=k,estimate=b,low=b-1.96*s,high=b+1.96*s,iterations=it+1)
            for k,b,s in zip(cols,beta,se)]

def run(book):
    scan={r['line']:r for r in load(D/'layout-scan.tsv')}
    lines={};groups=[];results=[]
    for a in paragraphs(book):
        for r in a:
            if r.name not in scan:continue
            g=scan[r.name]
            if not r.words[0].startswith(g['glyph']):continue
            lines[r.name]=dict(line=r.name,opening=int(r.start),large=int(g['large']),page=r.p,glyph=g['glyph'],
                **{k:float(g[k]) for k in ('height','gap','space')},**sequence(r))
    for op in (0,1):
        for large in (0,1):
            v=[r for r in lines.values() if r['opening']==op and r['large']==large]
            row=dict(opening=op,large=large,lines=len(v),pages=len(set(r['page'] for r in v)))
            for k in ('height','gap','space'):row[k]=np.median([r[k] for r in v])
            for f in ('C','K','G'):
                s=''.join(r[f] for r in v)
                row[f+'_N']=len(s);row[f+'_rate']=s.count('1')/len(s) if s else None
            groups.append(row)
    events=collect(book)
    for f in ('C','K'):
        data=[{**r,**lines[r['line']]} for r in events if r['line'] in lines and r['f']==f]
        assert len(data)==sum(r[f+'_N'] for r in groups)
        results+=model(data,f,3,'base')
        results+=model(data,f,3,'layout')
        results+=model(data,f,3,'no_space')
        for threshold in (2.5,3,3.5):results+=model(data,f,threshold,'glyph')
    for k,t in [('lines',list(lines.values())),('groups',groups),('results',results)]:write(D/f'{book}-layout-{k}.tsv',t)
if __name__=='__main__':
    for b in FILES:run(b)
