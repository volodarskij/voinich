from experiment import *
from collections import Counter
def fit(a,y,z,leaf):
    out=np.zeros(len(y))
    for f in set(leaf):
        t=leaf!=f;X=a[t];w=np.zeros(X.shape[1])
        for _ in range(10):
            p=sig(z[t]+X@w)
            H=X.T@(X*(p*(1-p))[:,None])+4*np.eye(len(w))
            w+=np.linalg.solve(H,X.T@(y[t]-p)-4*w)
        out[~t]=sig(z[~t]+a[~t]@w)
    return out
S=[];events=[];details=[];phase=[];reverse=[]
for book in ('ZL','IT'):
    lines=read('grid16/'+book+'.tsv')
    grid={r['page']+'.'+r['line']:r for r in lines}
    for mode in ('row','nearest'):
        R=[r for r in read('stage29/images/lines_scored.tsv') if r['book']==book and r['map']==mode]
        loc={r['loc']:r for r in R}
        assert len(loc)==367
        rows=[r for r in read('recurrence/'+book+'.tsv') if r['page']+'.'+r['line'] in loc]
        y=np.array([int(r['bit']) for r in rows]);p=np.array([float(r['page_static']) for r in rows]);z=np.log(p/(1-p))
        leaf=np.array([r['page'][:-1] for r in rows])
        F=[];add=[];ink=[]
        for r in rows:
            address=r['page']+'.'+r['line'];t=loc[address];g=grid[address]
            vec=np.array([1.,r['kind']=='D'])
            F.append(np.kron([1,1-int(g['linked']),int(t['pf']),int(r['word']=='2'),int(t['n'])/10],vec))
            add.append(int(t['star'])*vec)
            ink.append((int(t['fill'] or 0)*2-1)*vec if t['fill']!='-' else 0*vec)
        models={'old':p,'layout':fit(np.array(F),y,z,leaf),'star':fit(np.hstack([F,add]),y,z,leaf),'fill':fit(np.hstack([F,add,ink]),y,z,leaf)}
        for m,ref in [('layout','old'),('star','layout'),('fill','star'),('fill','old')]:
            for typ in ['QD','Q','D']:
                t=np.array([r['kind'] in typ for r in rows])
                a,b=models[m],models[ref];d=loss(y,b)-loss(y,a)
                S.append([book,mode,typ,m,ref,sum(t),*np.round([loss(y,a)[t].mean(),((a>=.5)==y)[t].mean(),d[t].mean(),*[d[t&(leaf==f)].mean() for f in sorted(set(leaf))]],6)])
        # Compare filled/empty stars and their effect at the two possible line addresses.
        diffs=[]
        for page in sorted(set(r['page'] for r in rows)):
            t=[a for a in R if a['star']=='1' and a['loc'].split('.')[0]==page]
            prev=None
            for a in t:
                ix=np.array([r['page']+'.'+r['line']==a['loc'] for r in rows])
                qbits=''.join(r['bit'] for r,i in zip(rows,ix) if i and r['kind']=='Q')
                dbits=''.join(r['bit'] for r,i in zip(rows,ix) if i and r['kind']=='D')
                l=loss(y,p)[ix].mean() if ix.any() else None
                if prev!=None and l!=None:
                    diffs.append((page,a['row'],l))
                prev=l
                events.append([book,mode,a['loc'],a['row'],a['fill'],grid[a['loc']]['hex'],qbits,dbits,l])
        for page,row,v in diffs:
            if page=='f115r' and int(row)==(19 if mode=='row' else 18):
                phase.append([book,mode,row,v,1+sum(s>v for _,_,s in diffs),len(diffs)])
        # Reverse direction: spot star rows or fill using text only.
        for task in ('star','fill'):
            rs=[r for r in R if r[task]!='-']
            yy=np.array([int(r[task]) for r in rs]);fl=np.array([r['loc'].split('.')[0][:-1] for r in rs])
            fs=[]
            for r in rs:
                g=grid[r['loc']];h=g['hex']
                fs.append([1,int(r['n'])/10,int(r['row'])/50,*[h.count(c)/len(h) for c in '0123456789ABCDEF'],int(r['pf']),int(r['mid'])])
            for i,typ in [(3,'length'),(19,'grid16'),(21,'grid16+pf')]:
                prob=fit(np.array(fs)[:,:i],yy,np.zeros(len(yy)),fl)
                reverse.append([book,mode,task,typ,len(yy),*np.round([loss(yy,prob).mean(),((prob>=.5)==yy).mean(),.5*((prob[yy==1]>=.5).mean()+(prob[yy==0]<.5).mean())],5)])
save('stars','book map kind model ref n bits accuracy gain f112 f113 f114 f115',S)
save('events','book map address row filled hex Q D bitsOld',events)
save('exception','book map row bitsOld rankDescending n',phase)
save('reverse','book map task model n bits accuracy balanced',reverse)
