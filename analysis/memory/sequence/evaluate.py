"""Loss per event. Collapse duplicates before any summary."""
import csv,math
from inputs import np,D,LIMITS,load,NAMES
from prepare import CHOICES
MODES=['base','count','rnn','lstm','mamba']
def read_probs(ed):
    arrays={}
    for m in MODES:
        with np.load(D/ed/(m+'.npz')) as file:arrays[m]=file['p'].astype(float).mean(0)
    arrays['ensemble']=(arrays['rnn']+arrays['lstm']+arrays['mamba'])/3
    arrays['combined']=(arrays['ensemble']+arrays['count'])/2
    return arrays
def write(path,rows):
    with open(path,'w') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
def loss(y,p):
    return -np.log2(np.maximum(1e-12,p[np.arange(len(y)),y]))
def check(d,q):
    # Enumerate all sign swaps of quire totals. Near-zero observations count as ties.
    units=np.unique(q)
    v=np.array([d[q==u].sum() for u in units])
    sims=np.array([0.])
    for s in v:sims=np.r_[sims+s,sims-s]
    omit=[(v.sum()-x)/(len(d)-sum(q==k)) for k,x in zip(units,v) if not np.all(q==k)]
    return dict(n=len(d),gain=round(float(d.mean()),7),wins=int((v>1.e-7).sum()),quires=len(v),
             omit_min=round(min(omit),7) if omit else None,omit_max=round(max(omit),7) if omit else None,
             p=round(float((abs(sims)>=abs(v.sum())-1.e-8).mean()),7))
def summary(ed):
    a=load(ed)
    arrays=read_probs(ed)
    q,y=a['q'],a['y']
    records=[]
    tests=[]
    details=[]
    quire=[]
    for task,name in enumerate(NAMES):
        mask=a['task']==task
        levels={}
        ref=loss(y,arrays['base'][0])
        def record(model,scope,p):
            d=loss(y,p)
            levels[model,scope]=d
            records.append(dict(task=name,model=model,scope=scope,n=int(mask.sum()),bits=round(d[mask].mean(),7),
                        accuracy=round(100*(p.argmax(1)[mask]==y[mask]).mean(),4),
                        correct=int((p.argmax(1)[mask]==y[mask]).sum()),gain_over_base=round((ref-d)[mask].mean(),7)))
        for m,v in arrays.items():
            for i,scope in enumerate(LIMITS):record(m,scope,v[i])
        record('ai33','page',a['prior_SPAM_page'])
        record('ai33_base','line',a['prior_base'])
        for m in list(arrays.keys())[1:]:
            pairs=[(m,LIMITS[i],m,LIMITS[i+1]) for i in range(len(LIMITS)-1)]
            pairs+=[('count','page',m,'page'),('base','line',m,'page'),('ai33','page',m,'page')]
            for m1,x,m2,z in pairs:
                if (m1,x)==(m2,z):continue
                delta=levels[m1,x]-levels[m2,z]
                pre=int(task==1 and m2=='ensemble' and ((m1=='ensemble' and x in LIMITS[:3]) or m1=='count'))
                rec=dict(task=name,first=m1+'_'+x,second=m2+'_'+z,primary=pre,**check(delta[mask],q[mask]))
                tests.append(rec)
                if pre:
                    for key in np.unique(q):
                        k=mask&(q==key)
                        quire.append(dict(first=rec['first'],second=rec['second'],q=key,n=k.sum(),gain=round(delta[k].mean(),7),total=round(delta[k].sum(),5)))
        options=CHOICES[task]
        for j in np.flatnonzero(mask):
            row=dict(id=a['id'][j],q=q[j],task=name,frame=a['mask'][j],real=a['word'][j])
            for m,k in [('base',0),('count',2),('rnn',2),('lstm',2),('mamba',2),('ensemble',0),('ensemble',1),('ensemble',2),('ensemble',3),('ensemble',4),('combined',2)]:
                p=arrays[m][k,j]
                key=m+'_'+LIMITS[k]
                row[key]=a['mask'][j].replace('*',options[p.argmax()-2*task])
                row['p_'+key]=round(p[y[j]],5)
            details.append(row)
    for name,rows in [('models',records),('contrasts',tests),('primary_quires',quire),('predictions',details)]:
        write(D/ed/(name+'.tsv'),rows)
    for r in tests:
        if r['primary']:print(ed,r)
if __name__=='__main__':
    for e in ['ZL','IT']:summary(e)
