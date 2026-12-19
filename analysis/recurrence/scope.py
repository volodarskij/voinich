from baseline import *
def online(rows,labels,level,window=0):
    state={};out=[]
    for r,l in zip(rows,labels):
        zone={'page':r['page'],'quire':l['quire'],'language':(l['quire'],l['lang']),'line':(r['page'],r['line']),'segment':l['segment']}[level]
        key=zone,r['kind']
        g,h,history=state.get(key,(0,0,[]))
        p=float(r['base']);b=int(r['bit'])
        out.append(np.log(p/(1-p))+g/(2+h))
        x=b-p;v=p*(1-p)
        g+=x;h+=v
        if window:
            history.append((x,v))
            if len(history)>window:
                x,v=history.pop(0);g-=x;h-=v
        state[key]=g,h,history
    return np.array(out)
def L(y,z):return (np.logaddexp(0,z)-y*z)/np.log(2)
scores=[]
for book in ('ZL','IT'):
    with (D/(book+'.tsv')).open() as f:rows=list(csv.DictReader(f,delimiter='\t'))
    labels=read('modifiers/'+book+'.tsv')
    assert all(r[k]==l[k] for r,l in zip(rows,labels) for k in ('page','line','word','kind','bit'))
    qs=np.array([r['quire'] for r in labels]);y=np.array([int(r['bit']) for r in rows])
    z=online(rows,labels,'page')
    assert np.max(abs(1/(1+np.exp(-z))-np.array([float(r['page_local']) for r in rows])))<2e-6
    for level,w in [('line',0),('segment',0),('page',0),('quire',0),('language',0)]+[(s,j) for s in ('page','quire') for j in (4,16,64)]:
        opt=online(rows,labels,level,w)
        d=L(y,z)-L(y,opt)
        g=np.array([[d[qs==q].sum(),sum(qs==q)] for q in sorted(set(qs))])
        b=g[np.random.default_rng(70).integers(len(g),size=(5000,len(g)))].sum(1)
        scores.append([book,level,w,*np.round([L(y,opt).mean(),np.mean((opt>=0)==y),d.mean(),*np.quantile(b[:,0]/b[:,1],[.025,.975])],6)])
save('scope.tsv','book scope window bits accuracy gainOverPage low high',scores)
