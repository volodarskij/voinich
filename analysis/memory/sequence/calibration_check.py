"""Rebuild both variants of the viewer, compare with the old model and audit exports."""
import csv
from functools import lru_cache
import numpy as np
from inputs import load,D,NAMES
from evaluate import check,write
from prepare import CHOICES

@lru_cache(maxsize=60000)
def close(a,b):
    if len(a)>len(b):a,b=b,a
    if len(b)==len(a):return sum(u!=v for u,v in zip(a,b))<=1
    return len(b)==len(a)+1 and any(b[:j]+b[j+1:]==a for j in range(len(b)))

def recalc(ed,save):
    x=load(ed)
    with (D/ed/'calibrated.tsv').open() as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    assert len(rows)==len(x['y'])
    summary=[]
    for task,name in enumerate(NAMES):
        choices=CHOICES[task]
        indices=np.flatnonzero(x['task']==task)
        original=x['prior_SPAM_page'][indices,2*task:2*task+len(choices)].copy()
        original/=original.sum(1,keepdims=True)
        ans=x['y'][indices]-2*task
        coded=np.eye(len(choices))[ans]
        line=x['line'][indices].tolist()
        frames=x['mask'][indices].tolist()
        q=x['q'][indices]
        full=np.empty_like(original)
        distant=np.empty_like(original)
        prev=None
        for j,i in enumerate(indices):
            r=rows[i]
            assert (r['id'],r['task'],r['frame'],r['real'])==(x['id'][i],name,frames[j],x['word'][i])
            if x['page'][i]!=prev:
                prev=x['page'][i]
                seen=np.zeros(len(choices))
                expected=seen.copy()
                first=j
            def decode(p):return frames[j].replace('*',choices[p.argmax()])
            def verify(key,v):
                a=np.fromstring(r[key],sep=',')
                assert a.shape==v.shape and np.max(np.abs(a-v))<5.1e-7,(i,key,a,v)
            verify('p_before',original[j])
            assert decode(original[j])==r['previous']
            assert int(r['n'])==j-first
            verify('observed',seen)
            verify('expected',expected)
            keep=[k for k in range(first,j) if line[k]!=line[j] and not close(frames[j],frames[k])]
            for table,counts,pr,key,word in [(full,seen,expected,'p_after','updated'),
                  (distant,coded[keep].sum(0),original[keep].sum(0),'p_distant','distant')]:
                logw=np.log(original[j])+np.log(counts+4.)-np.log(pr+4.)
                table[j]=np.exp(logw-np.logaddexp.reduce(logw))
                verify(key,table[j])
                assert decode(table[j])==r[word]
            seen+=coded[j]
            expected+=original[j]
        for tag,p in [('full',full),('distant',distant)]:
            k=np.arange(len(ans))
            old=original.argmax(1)==ans
            new=p.argmax(1)==ans
            delta=np.log2(p[k,ans]/original[k,ans])
            small=~np.isin(q,['M','T'])
            row=dict(task=name,history=tag,previous=old.sum(),updated=new.sum(),
                     repaired=(new&~old).sum(),spoiled=(old&~new).sum(),
                     bits=round(-np.log2(p[k,ans]).mean(),7),
                     other14_gain=round(delta[small].mean(),7),other14_net=int(new[small].sum()-old[small].sum()),
                     **check(delta,q))
            summary.append(row)
    path=D/ed/'paired.tsv'
    if save:write(path,summary)
    with path.open() as f:
        assert list(csv.DictReader(f,delimiter='\t'))==[{k:str(v) for k,v in row.items()} for row in summary]
    print('Checked all forecasts',ed,len(rows))

if __name__=='__main__':
    import sys
    for ed in ['ZL','IT']:recalc(ed,'--save' in sys.argv)
