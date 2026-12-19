"""One stream for each type of masked response, in IVTFF order, no interleaving."""
from pathlib import Path
import numpy as np
import csv,sys
D=Path(__file__).resolve().parent
A=D.parents[1]
sys.path.insert(0,str(A/'ai33/scribe'))
from prepare import read,hide,frame_code,styles,lctx,FOLDS,K
LIMITS=['line','paragraph','page','section','hand']
NAMES=['kt','prefix']
def create(ed):
    buckets=[[],[]]
    group=np.zeros(5,dtype=int)
    prev=None
    for r in read(ed):
        if r.kind!='P0':continue
        diff=5 if (not prev or (r.q,r.hand,r.lang)!=(prev.q,prev.hand,prev.lang)) else (
            4 if r.ill!=prev.ill else 3 if r.p!=prev.p else 2 if r.start or prev.end else 1)
        group[:diff]+=1
        for i,w in enumerate(r.words):
            for task in range(2):
                v=hide(w,task)
                if v is None:continue
                s,y=v
                gap=int(i>0 and r.cuts[i-1]=='<->')
                z=styles(r,i,task,gap)
                key=r.name+'.w'+str(i+1)
                buckets[task].append((key,w,s,task,y+2*task,r.q,r.hand,r.lang,r.ill,r.p,
                    i,gap,int(r.start),*group.copy(),frame_code(s),lctx(r.words,i,task),z))
        prev=r
    records=buckets[0]+buckets[1]
    cols=['id','word','mask','task','y','q','hand_id','lang','ill','page_id','pos','gap','head',*LIMITS]
    out=D/ed
    out.mkdir(exist_ok=True)
    with (out/'events.tsv').open('w') as stream:
        writer=csv.writer(stream,delimiter='\t',lineterminator='\n')
        writer.writerow(cols)
        writer.writerows(r[:-3] for r in records)
    idx={k:i for i,k in enumerate(cols)}
    data={c:np.array([r[i] for r in records]) for c,i in idx.items()}
    for k in LIMITS:data[k]+=100000*data['task']
    data['fold']=np.array([next(j for j,fold in enumerate(FOLDS) if q in fold) for q in data['q']])
    for name,i in [('x',-3),('ctx',-2),('style',-1)]:data[name]=np.asarray([r[i] for r in records],dtype='float32' if i!=-3 else 'int64')
    n=len(records)
    assert np.all(np.diff(data['task'])>=0)
    for k in LIMITS:
        gid=data[k]
        assert np.all(np.diff(gid)>=0)
        assert not np.any((np.diff(gid)==0)&((np.diff(data['fold'])!=0)|(data['q'][1:]!=data['q'][:-1])))
    former=A/'ai33'/'scribe'/ed
    with (former/'positions.tsv').open() as f:
        ix={(r['id'],int(r['task'])):i for i,r in enumerate(csv.DictReader(f,delimiter='\t'))}
    align=np.array([ix[k,t] for k,t in zip(data['id'],data['task'])])
    assert np.array_equal(np.sort(align),np.arange(n))
    with np.load(former/'input.npz') as prev_data:
        for new,old in [('y','y'),('fold','f'),('ctx','c'),('style','z'),('x','x')]:
            assert np.array_equal(data[new],prev_data[old][align]),new
    for old in ['SPAM_page','base']:
        p=np.load(former/(old+'.npz'))['v'][:,align,:6].astype(float).mean(0)
        data['prior_'+old]=p
    np.savez_compressed(out/'inputs.npz',**data)
    print(ed,n,'(positions, sections):',[(k,len(np.unique(data[k]))) for k in LIMITS])
def load(ed):
    with np.load(D/ed/'inputs.npz') as file:return dict(file)
if __name__=='__main__':
    for ed in ['ZL','IT']:create(ed)
