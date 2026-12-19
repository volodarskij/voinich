from adapt import update
from evaluate import D,NAMES,load,read_probs,loss,check,write,np
import re,sys
from prepare import CHOICES
from collections import defaultdict

def location(a,k):
    pool=defaultdict(list)
    result=[]
    prev=None
    for j in k:
        page=a['page_id'][j]
        leaf=re.match(r'f[0-9]+',page)[0]
        key=tuple(a[field][j] for field in ('q','hand_id','lang','ill'))
        if page!=prev:
            target=[]
            donor=next((x for other,x in reversed(pool[key]) if other!=leaf and '-' not in key),[])
            pool[key].append((leaf,target))
            prev=page
        if donor and target:
            n=min(len(donor),len(target),32)
            result.append((j,len(target),target[-n:],donor[-n:]))
        target.append(j)
    return result

def calculate(ed):
    a=load(ed)
    raw=read_probs(ed)
    y=a['y']
    onehot=np.eye(6)[y]
    totals=[]
    details=[]
    for t,name in enumerate(NAMES):
        m=a['task']==t
        sel=location(a,np.flatnonzero(m))
        k=np.array([i for i,*_ in sel])
        sizes=np.array([v[1] for v in sel])
        current=[v[2] for v in sel]
        foreign=[v[3] for v in sel]
        q=a['q'][k]
        for key,p in [('base',raw['base'][0]),('ai33',a['prior_SPAM_page'])]:
            p=p/p.sum(1,keepdims=True)
            uncorrected=loss(y[k],p[k])
            def apply(sets):
                obs=np.stack([onehot[ix].sum(0) for ix in sets])
                exp=np.stack([p[ix].sum(0) for ix in sets])
                corrected=p[k]*(obs+4)/(exp+4)
                return loss(y[k],corrected/corrected.sum(1,keepdims=True))
            own=apply(current)
            other=apply(foreign)
            for tag,mask in [('all',sizes>0),('first8',sizes<8)]:
                totals.append(dict(task=name,model=key,subset=tag,base=round(uncorrected[mask].mean(),6),
                    own=round(own[mask].mean(),6),foreign=round(other[mask].mean(),6),
                    **check((other-own)[mask],q[mask])))
            if key=='ai33':
                col=slice(2*t,2*t+len(CHOICES[t]))
                u,evidence=update(a,p[m,col],t)
                v,_=update(a,p[m,col],t,True)
                for i,j in enumerate(np.flatnonzero(m)):
                    obs,exp=evidence[i]
                    vec=lambda x:','.join(str(round(float(z),6)) for z in x)
                    propose=lambda x:a['mask'][j].replace('*',CHOICES[t][x.argmax()])
                    details.append(dict(id=a['id'][j],task=name,frame=a['mask'][j],real=a['word'][j],
                        previous=propose(p[j,col]),updated=propose(u[i]),distant=propose(v[i]),n=int(obs.sum()),
                        observed=vec(obs),expected=vec(exp),p_before=vec(p[j,col]),p_after=vec(u[i]),p_distant=vec(v[i])))
                x=a['y'][m]-2*t
                for variant,r in [('all',u),('distant',v)]:
                    print(ed,name,variant,'n',len(x),'correct',int((r.argmax(1)==x).sum()),'bits',round(loss(x,r).mean(),6))
    write(D/ed/'donor.tsv',totals)
    write(D/ed/'calibrated.tsv',details)
if __name__=='__main__':
    for e in ['ZL','IT']:calculate(e)
