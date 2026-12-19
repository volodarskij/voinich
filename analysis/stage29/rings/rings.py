"""Run python3 rings.py. Needs Python 3.10+ and numpy. Writes all outputs next to script."""
from freeze import DIR,Z,I,rx,TRAIN,TEST
import csv, re, hashlib, itertools, functools
from collections import defaultdict
import numpy as np

@functools.lru_cache(None)
def lev(a,b):
    if abs(len(a)-len(b))>2: return 3
    if a==b: return 0
    row=list(range(len(b)+1))
    for j,u in enumerate(a):
        last=row
        row=[j+1]
        for i,v in enumerate(b):
            row.append(min(last[i]+(u!=v),row[-1]+1,last[i+1]+1))
    return min(3,row[-1])

def clean(raw):
    s=re.sub(r'<![^>]*>','',raw).replace('<->','.').replace('{','').replace('}','')
    s=re.sub(r'@\d+;','?',s)
    s=re.sub(r'\[([^]:]*):[^]]*\]',lambda m: '?'*max(1,len(m[1])),s)
    return re.sub(r'[.,]+','.',s).strip('.')
def eligible(t):
    return bool(re.fullmatch('[a-z]{4,}',t))
def candidates(s,origin,direction):
    words=list(re.finditer('[^.]+',s))
    for i,m in enumerate(words):
        for n in words[i:i+2]:
            part=s[m.start():n.end()]
            if eligible(part.replace('.','')):
                pos=(origin+direction*360*(m.start()+n.end())/len(s))%720
                yield part,pos
def dist(a,b):
    return abs((a-b+360)%720-360)
def load(src):
    raw={}
    for line in src.read_text().splitlines():
        if (m:=rx.match(line)) and m[2] in TRAIN+TEST:
            raw[m[1]]=line[m.end():]
    return raw
def inv(groups): # exact null via probability generating functions
    pmf=np.array([1.])
    for group in groups:
        pmf=np.convolve(pmf,np.bincount(group)/len(group))
    return pmf
def stats(ms,pairs=False):
    groups=[]
    for M in ms:
        n=len(M)
        if pairs:
            for a in range(0,n-1,2):
                groups.append([M[a,a]+M[a+1,a+1],M[a,a+1]+M[a+1,a]])
            if n%2: groups.append([M[-1,-1]])
        else:
            groups.append([sum(M[i,(i+k)%n] for i in range(n)) for k in range(n)])
    observed=sum(g[0] for g in groups)
    expected=sum(sum(g)/len(g) for g in groups)
    pmf=inv(groups)
    return int(observed),round(float(expected),3),round(float(pmf[observed:].sum()),7)
def evaluate(src,subset,mode,detail=None):
    raw=load(src)
    rings=defaultdict(list)
    for r in csv.DictReader((DIR/'targets.tsv').read_text().splitlines(),delimiter='\t'):
        if r['subset']==subset: rings[r['cc']].append(r)
    cc={m[1]:int(m[4])*60+int(m[5]) for line in Z.read_text().splitlines()
        if (m:=rx.match(line)) and m[3]=='Cc' and m[2] in TRAIN+TEST}
    page_ms=defaultdict(list)
    planted=[]; all_hits=[]; nlabels=0
    for ring,rows in rings.items():
        page=rows[0]['page']
        if mode=='inner':
            idx=list(cc).index(ring)+1
            if idx>=len(cc) or list(cc)[idx].split('.')[0]!=page: continue
            ring=list(cc)[idx]
        start=cc[ring]
        d=-1 if mode=='reverse' else 1
        choices=list(candidates(clean(raw[ring]),start,d))
        angles=np.array([(int(r['figure_min'])+(360 if mode=='opposite' else 0))%720 for r in rows])
        angles_cc=np.array([t for _,t in choices])
        close=dist(angles[:,None],angles_cc[None,:])<=60
        n=len(rows)
        M=np.zeros((n,n),dtype=int); pos=M.copy(); one=M.copy(); valid=np.zeros(n,dtype=bool)
        def comp(x):
            costs=np.array([lev(x,w.replace('.','')) for w,t in choices])
            scores=np.array([16,4,1,0])[costs]
            return scores,(close*scores).max(axis=1)
        for i,r in enumerate(rows):
            label=r['label']
            y=clean(raw[label]).replace('.','')
            if mode=='main':
                ds=dist(angles[i],angles_cc)
                idx=min((j for j,(w,t) in enumerate(choices) if '.' not in w),key=lambda j:ds[j])
                x=choices[idx][0]
                if ds[idx]<=60:
                    pos[i]=comp(x)[1]
                    changed=('y' if x[0]=='o' else 'o')+x[1:]
                    one[i]=comp(changed)[1]
            if not eligible(y): continue
            valid[i]=True
            nlabels+=1
            scores,M[i]=comp(y)
            if mode=='main':
                for j,(w,t) in enumerate(choices):
                    if scores[j]==16: all_hits.append((label,raw[label],ring,w,int(angles[i]),round(t,1),round(float(ds[j]),1)))
                if detail:
                    def best(js):
                        if not len(js): return ['','','']
                        k=max(js,key=lambda j:(scores[j],-ds[j]))
                        return [choices[k][0],round(float(angles_cc[k]),1),int(scores[k])]
                    detail.writerow([src.name,subset,label,raw[label],ring,angles[i],*best(np.where(close[i])[0]),*best(range(len(choices))),round(float(M[i].mean()),3)])
        page_ms[page].append(M)
        planted.append((pos,one,valid))
    ms=sum(page_ms.values(),[])
    print(src.name,subset,mode,len(ms),sum(map(len,ms)),nlabels,'cyclic',stats(ms),'pair',stats(ms,True))
    if mode=='main':
        print('per page',[(k,*stats(v)) for k,v in page_ms.items()])
        a=np.concatenate([m.diagonal() for m in ms])
        print('counts',[(s,int(sum(a==s)),round(float(sum((m==s).sum()/len(m) for m in ms)),3)) for s in (16,4,1)])
        print('all exact',all_hits)
    return ms,planted
def power(ms,planted,edit=0):
    # Simulate a null background by independently rotating each ring, then inject full copies.
    rng=np.random.default_rng(202629)
    for frac in ([0.,0.05,0.10,0.20] if not edit else [0.05,0.10,0.20]):
        vals=[]
        for _ in range(500):
            sim=[]; copies=0
            for M,(exact,one,valid) in zip(ms,planted):
                k=rng.integers(len(M))
                rot=np.roll(M,k,axis=0)
                P=one if edit else exact
                mask=(rng.random(len(M))<frac)&(exact.diagonal()==16)&np.roll(valid,k)
                copies+=mask.sum()
                rot[mask]=P[mask]
                sim.append(rot)
            p=stats(sim)[-1]
            q=stats(sim,True)[-1]
            vals.append((copies,p<=.05,p<=.05 and q<=.05))
        print('power edit=',edit,frac,'copies, cyclic, cyclic+pair',np.mean(vals,axis=0))
if __name__=='__main__':
    for x in (DIR/'freeze.sha256').read_text().splitlines():
        digest,name=x.split()
        assert hashlib.sha256((DIR/name).read_bytes()).hexdigest()==digest
    with (DIR/'comparison.tsv').open('w') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow('source subset label text cc minute local local_min local_score overall overall_min overall_score rot_mean'.split())
        for subset,src in itertools.product(['discovery','test'],[Z,I]):
            for mode in ['main','inner','reverse','opposite']:
                m,p=evaluate(src,subset,mode,out)
                if subset=='test' and src==Z and mode=='main': test=(m,p)
    print('ZL test minus f73v',stats(test[0][:-2]),stats(test[0][:-2],True))
    power(*test)
    power(*test,edit=1)
