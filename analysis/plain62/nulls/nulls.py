import os,subprocess,csv,itertools,random,sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
import paths
def solve(data,queries):
    body='\n'.join([f'{len(data)} {len(queries)}',*data,*queries])+'\n'
    s=subprocess.run([D/'solver'],input=body,text=True,capture_output=True,check=True,env={**os.environ,'OMP_NUM_THREADS':'3'})
    hits=[]
    assert len(s.stdout.splitlines())==len(queries)
    for row,text in zip(s.stdout.splitlines(),queries):
        k,z,*pos=map(int,row.split())
        assert len(pos)==k and z>=0
        seq=data[z]
        key=dict(zip((seq[p] for p in pos),text))
        assert len(set(key.values()))==len(key)
        span=seq[pos[0]:pos[-1]+1]
        nulls=''.join(sorted(set(span)-key.keys()))
        assert ''.join(key.get(c,'') for c in span)==text[:k]
        hits.append((k,z,pos[0],pos[-1],text[:k],span,nulls,','.join(f'{a}={b}' for a,b in key.items())))
    return hits
def verify():
    rng=random.Random(632)
    cases=0
    for _ in range(10):
        data=[''.join(rng.choices('abcdefg',k=rng.randrange(9,43))) for _ in range(2)]
        targets=[''.join(rng.choices('xyzws',k=rng.randrange(3,14))) for _ in range(32)]
        def pat(s):
            d={};return tuple(d.setdefault(c,len(d)) for c in s)
        allowed=set()
        for bitmask in range(1,128):
            for s in data:
                sub=''.join(c for c in s if (bitmask>>(ord(c)-97))&1)
                for i in range(len(sub)):
                    for j in range(i+1,min(i+13,len(sub))+1):allowed.add(pat(sub[i:j]))
        for target,hit in zip(targets,solve(data,targets)):
            assert max(j for j in range(1,len(target)+1) if pat(target[:j]) in allowed)==hit[0]
            cases+=1
    print('Brute',cases,flush=True)
def experiment():
    targets=list(csv.DictReader((D.parent/'binary/targets.tsv').open(),delimiter='\t'))[::24]
    assert len(targets)==50
    qs=[x['text'] for x in targets]
    rng=random.Random(7564);control=[]
    for q in qs:
        abc=list('abcdefghijklmnopqrstuvwxyz');rng.shuffle(abc)
        main=dict(zip(sorted(set(q)),abc));null=abc[len(main):]
        assert len(null)>=4
        control.append(''.join(''.join(rng.choices(null,k=6))+main[x] for x in q))
    check=solve(control,qs)
    assert all(r[0]==20 and len(r[6])>=4 for r in check)
    print('Control',len(check),flush=True)
    records=[]
    for v in ['IT','ZL','shuffleIT','shuffleZL']:
        for n in [0,1]:
            seqs=[]
            for p,lines,wide in paths.real(v[-2:],v.startswith('shuffle')):
                if wide:continue
                q=''.join(paths.compact(w) if n else w for l in lines for w in l)
                for direction,d in [('+',1),('-',-1)]:
                    offset=0
                    for segment in q[::d].split('|'):
                        if segment:seqs.append((p,direction,offset,segment))
                        offset+=len(segment)+1
            r=solve([s[-1] for s in seqs],qs)
            for i,(k,z,a,b,*rest) in enumerate(r):
                page,d,o,_=seqs[z]
                records.append((v,n,i,targets[i]['source'],qs[i],k,page,d,a+o,b+o,*rest))
            print(v,n,max(x[0] for x in r),flush=True)
    for file,hdr,rows in [('max.tsv','edition units id source target length page direction start end matched span deleted key',records),('control.tsv','n row start end matched span deleted key',check)]:
        with (D/file).open('w') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(hdr.split());w.writerows(rows)
if __name__=='__main__':verify();experiment()
