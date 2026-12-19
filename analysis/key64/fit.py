"""Fit candidates using training and selection only. No access to split 2 or the answers."""
from channels import *
from solver import execute,check,decode
fields='id lang direction table n_train gain_train n_val gain_val entropy_val fresh_val train_noise val_noise round use_noise train selection'
def score(raw,stage):
    i,l,d,key,n,gt,m,gv,e,j,nt,nv=raw
    noisy=int(nv>gv)
    return [*raw,stage,noisy,nt if noisy else gt,nv if noisy else gv]
def better(t):
    return t[-1],t[-2],-t[0],t[1],t[2],t[3]
def collect(name,threads):
    table=read_tsv(B/f'out/{name}_channels.tsv')
    if not table:raise ValueError(name)
    start=time.monotonic()
    dest=B/f'out/{name}_trial.tsv'
    if not dest.exists():
        initial=[]
        for j,r in enumerate(execute(load(name),1800,3,threads)):
            initial.append(score(r,1))
            if j%2500==2499:print(name,j+1,round(time.monotonic()-start,1),flush=True)
        assert len(initial)==sum(10 if len(t['alphabet'])<=19 else 2 for t in table)
        tsv(dest,fields,initial)
    else:
        initial=[[int(r['id']),r['lang'],int(r['direction']),r['table'],
                  int(r['n_train']),float(r['gain_train']),int(r['n_val']),float(r['gain_val']),float(r['entropy_val']),int(r['fresh_val']),
                  float(r['train_noise']),float(r['val_noise']),int(r['round']),int(r['use_noise']),float(r['train']),float(r['selection'])] for r in read_tsv(dest)]
    initial.sort(key=better,reverse=True)
    mask=Counter()
    for r in initial[:24]:mask[r[0]]|=1<<ORDER.index(r[1])
    updates=( (idx,z^0xc62d11af,k,a,b,mask[idx]) for idx,z,k,a,b in load(name,ids=set(mask)) )
    extra=[score(r,2) for r in execute(updates,3600,9,threads)]
    tsv(B/f'out/{name}_refined.tsv',fields,extra)
    scenario=sorted(initial+extra,key=better,reverse=True)
    unique=[];seen=set()
    for r in scenario:
        if tuple(r[:4]) in seen:continue
        seen.add(tuple(r[:4]));unique.append(r)
    shortlist=unique[:24]
    positive=[r for r in unique if min(r[-1],r[-2])>0]
    if positive and positive[0] not in shortlist:shortlist.append(positive[0])
    path=B/f'out/{name}_selected.tsv'
    finalists=[];idxs={r[0] for r in shortlist}
    db={i:(a,b) for i,_,_,a,b in load(name,idxs)}
    for ranking,r in enumerate(shortlist,1):
        i,l,d,k=r[:4];a=table[i]
        tail='_15' if r[-3] else ''
        for z,ref in zip(db[i],r[-2:]):
            n,g,e=check(l,k,z[::d],tail)
            assert abs(g-ref)<1e-6,(name,i,g,ref)
        finalists.append((ranking,a['extraction'],a['alphabet'],*r))
    tsv(path,'rank method alphabet '+fields,finalists)
    fixed=[B/'channels.py',B/'fit.py',B/'recover.cpp',B/'solver.py',B/'linguistic.py',B/'noise.py',B/'SEARCH.md',B/'PLAN.md',B/'out/training.tsv',B/f'out/{name}_channels.tsv',dest,B/f'out/{name}_refined.tsv',path]
    (B/f'out/{name}_before.sha256').write_text(''.join(f'{sha(p)}  {p.relative_to(B)}\n' for p in fixed))
    print(name,len(table),len(initial),len(extra),'qualified',len(positive),'best',shortlist[0][-1],round(time.monotonic()-start,1),flush=True)
if __name__=='__main__':
    for name in sys.argv[1:]:collect(name,int(os.environ.get('THREADS','2')))
