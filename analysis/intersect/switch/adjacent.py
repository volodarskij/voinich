"""Exploratory test: add neighbors' k/t as a single extra categorical feature."""
from switches import *
out=[['mode','line','slot','left','target','right','background','left_k','both_k',*titles]]
for mode in ('ZL','IT','ZL+'):
    rows=[r for r in records(mode) if r.valid and r.word in V and r.left and r.right]
    groups=np.array([r.q for r in rows])
    z=defaultdict(list)
    for r in rows:
        t,q,k=V[r.word]
        def nb(w):
            if w not in V or V[w][0]==t:return -1
            return V[w][-1]
        f=dict(T=t,Q=q,K=k,H=language[r.page],P=r.pos,L=r.left[-1],R=r.right[0],
               A=r.left[0],Z=r.right[-1],E=nb(r.left),F=nb(r.right))
        for c,h in f.items():z[c].append(h)
    z={key:np.asarray(v) for key,v in z.items()}
    y=2*z['Q']+z['K']
    z['G']=z['E']>=0
    z['J']=z['F']>=0
    p={}
    for name,feat in [('base','THPLRAZGJ'),('left','THPLRAZGJE'),('both','THPLRAZGJEF')]:
        pq,_=cv(z,feat,z['Q'],groups)
        _,k=cv(z,feat+'Q',z['K'],groups)
        p[name]=np.column_stack((binary(k[0])*(1-pq[:,None]),binary(k[1])*pq[:,None]))
    for scope,m in [('all',np.ones(len(rows),bool)),('either',z['G']|z['J']),('both',z['G']&z['J'])]:
        aggregate(mode,scope,y[m],{key:v[m] for key,v in p.items()},groups[m],
                  [('base','left'),('base','both'),('left','both')])
    for i,r in enumerate(rows):
        if r.line in known:
            preds=[titles[w[i].argmax()]+z['T'][i] for w in p.values()]
            out.append([mode,r.line,r.number,r.left,r.word,r.right,*preds,*np.round(p['both'][i],6)])
    for name,x in [('extra_examples',out),('extra_score',summary),('extra_gain',gains)]:save(name+'.tsv',x)
