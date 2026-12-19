"""One fixed observed/expected ratio per class. Prefix and k/t histories never mix."""
from inputs import A,D,NAMES,load,np
from prepare import near,CHOICES
from evaluate import loss,check,write,read_probs
import csv,json,sys
from functools import lru_cache

@lru_cache(maxsize=60000)
def similar(s,u):
    return s==u or near(s,u)

def update(a,p,task,exclude=False):
    obs=np.flatnonzero(a['task']==task)
    prev=None
    updated=np.zeros((len(obs),p.shape[1]))
    evidence=[]
    forms=a['mask'][obs].tolist()
    page=a['page'][obs]
    lines=a['line'][obs]
    y=a['y'][obs]-2*task
    z=np.eye(p.shape[1])[y]
    p=p/p.sum(1,keepdims=True)
    for i in range(len(obs)):
        if prev!=page[i]:
            start=i
            prev=page[i]
        section=slice(start,i)
        if exclude:
            section=np.array([h for h in range(start,i) if lines[h]!=lines[i] and not similar(forms[h],forms[i])],int)
        counts=z[section].sum(0)
        expected=p[section].sum(0)
        proposal=p[i]*(4+counts)/(4+expected)
        updated[i]=proposal/proposal.sum()
        evidence.append((counts,expected))
    return updated,evidence

def discrepancies(a,pred):
    folder=A/'stage31/visual'
    positions={v['id']:v for v in json.loads((folder/'key.json').read_text())}
    evals=[]
    rows={key:i for i,key in enumerate(a['id'][a['task']==0])}
    with (folder/'review.tsv').open() as f:
        for r in csv.DictReader(f,delimiter='\t'):
            if r['role']!='trial' or r['image'] not in ['k','t']:continue
            u=positions[r['id']]
            key=u['row']+'.w'+str(u['position']+1)
            match='index'
            if key not in rows or a['word'][rows[key]]!=u['word']:
                choices=[k for k,i in rows.items() if k.startswith(u['row']+'.w') and a['word'][i]==u['word']]
                if len(choices)!=1:
                    evals.append(dict(id=r['id'],where=key,match='unresolved',image=r['image']))
                    continue
                key=choices[0]
                match='unique'
            i=rows[key]
            assert u['word']==a['word'][i] and u['alt'].replace('k','*').replace('t','*')==a['mask'][i]
            evals.append(dict(id=r['id'],where=key,match=match,image=r['image'],zl=r['ZL'],it=r['IT'],
                **{m:'kt'[p[i].argmax()] for m,p in pred.items()},p_k=round(pred['base_full'][i,0],5)))
    evals.sort(key=lambda r:r['match']=='unresolved')
    write(D/'ZL'/'review.tsv',evals)
    matched=[r for r in evals if r['match']!='unresolved']
    print('image trials',len(evals),'available',len(matched),'k',sum(r['image']=='k' for r in matched))
    print({name:sum(r['image']==r[name] for r in matched) for name in ['zl','it',*pred]})

def build(ed):
    a=load(ed)
    ps=read_probs(ed)
    report=[]
    for t,name in enumerate(NAMES):
        m=a['task']==t
        y=a['y'][m]-2*t
        col=slice(2*t,2*t+len(CHOICES[t]))
        forecast={'base':ps['base'][0,m,col],'lstm':ps['lstm'][2,m,col],
            'ensemble':ps['ensemble'][2,m,col],'previous':a['prior_SPAM_page'][m,col]}
        for k,v in list(forecast.items()):
            forecast[k+'_full'],ev=update(a,v,t)
        forecast['base_distant'],_=update(a,forecast['base'],t,True)
        for k,p in forecast.items():
            l=loss(y,p)
            report.append(dict(task=name,model=k,bits=round(l.mean(),7),accuracy=round(100*(p.argmax(1)==y).mean(),4),
                 correct=int((p.argmax(1)==y).sum()),**check(loss(y,forecast['base'])-l,a['q'][m])))
        if ed=='ZL' and t==0:discrepancies(a,forecast)
    write(D/ed/'adapt.tsv',report)

def explain(ed,name,key):
    a=load(ed)
    t=NAMES.index(name)
    m=a['task']==t
    where=np.flatnonzero(a['id'][m]==key)
    if not len(where):raise SystemExit('Место отсутствует в этой задаче')
    i=where[0]
    p=read_probs(ed)['base'][0,m,2*t:2*t+len(CHOICES[t])]
    adj,stats=update(a,p,t)
    distant,_=update(a,p,t,True)
    obs,exp=stats[i]
    out=[]
    for j,part in enumerate(CHOICES[t]):
        out.append(dict(word=a['mask'][m][i].replace('*',part),seen=int(obs[j]),expected=round(exp[j],4),
                       base=round(p[i,j],5),page=round(adj[i,j],5),distant=round(distant[i,j],5)))
    print(json.dumps(dict(id=key,options=out,observed=a['word'][m][i]),indent=2))
if __name__=='__main__':
    if len(sys.argv)>1:explain(*sys.argv[1:])
    else:
        for ed in ['ZL','IT']:build(ed)
