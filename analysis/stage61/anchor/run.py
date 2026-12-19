"""Study the specific seven-ruler model in PLAN.md, using only local data."""
import os, sys, csv, itertools, json, hashlib
from pathlib import Path
import numpy as np
B=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(B.parents[1]/'stage38'))
import iv
assert hashlib.sha256((B/'PLAN.md').read_bytes()).hexdigest()==(B/'plan.sha256').read_text().split()[0]
signs='Рыбы Овен Телец Близнецы Рак Лев Дева Весы Скорпион Стрелец'.split()
pages=['f70v2','f70v1 f71r','f71v f72r1','f72r2','f72r3','f72v3','f72v2','f72v1','f73r','f73v']
rulers='Марс Солнце Венера Меркурий Луна Сатурн Юпитер'.split()
order=np.array([11]+list(range(9)))
decan=(order[:,None]*3+np.arange(3))%7
dom=np.array([6,0,2,3,4,1,3,2,0,6])
perm=np.array(list(itertools.permutations(range(5))))
shifts=np.array(list(itertools.product(range(3),repeat=5)))
turn=(np.arange(3)+shifts[:,:,None])%3
blocks=decan[5:][perm]
shifted=decan[5:][np.arange(5)[None,:,None],turn]
names=np.array(list(itertools.permutations(range(7))))
def table(path,header,rows):
    with (B/path).open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n'); w.writerow(header.split()); w.writerows(rows)
def read(book):
    rows=iv.read(book)
    chunks=[]; cc=[]
    for i,p in enumerate(pages):
        labels=[];words=[]
        for r in rows:
            if r.p not in p.split():continue
            if r.kind=='Cc':words.extend(w for w in r.words if w)
            if r.kind=='Lz' and r.name!='f70v2.33':
                labels.append((r.name,[w for w in r.words if w]))
                if r.name=='f72r2.19': labels.append(('missing',[]))
        assert len(labels)==(29 if i==0 else 30)
        cc.append(words)
        for j in range(3):
            chunks.append([row for n,row in enumerate(labels) if int((n+.5)*3/len(labels))==j])
    return chunks,cc
def parts(words):
    return {w[j:j+k] for w in words for k in [3,4,5] for j in range(len(w)-k+1)}
def features(chunks):
    sets=[[parts(words) for _,words in chunk] for chunk in chunks]
    keys=sorted(set.union(*(s for chunk in sets for s in chunk)))
    cols={x:i for i,x in enumerate(keys)}
    counts=np.zeros((30,len(keys)+7),int)
    for i,chunk in enumerate(sets):
        for s in chunk:
            for x in s:counts[i,cols[x]]+=1
    return counts,keys
Z,cz=read('ZL'); I,ci=read('IT')
assert [[a for a,w in group] for group in Z]==[[a for a,w in group] for group in I]
X,K=features(Z); it,ki=features(I)
M=['#'+str(i)+'#' for i in range(7)]
Y=np.zeros_like(X)
lookup={w:i for i,w in enumerate(ki)}
for j,k in enumerate(K):
    if k in lookup:Y[:,j]=it[:,lookup[k]]
K+=M
def learn(x):
    codes=[]
    for p in range(7):
        target=decan[:5].ravel()==p
        a=x[:15][target]; b=x[:15][~target]
        ns=np.array([len(g) for g in Z[:15]])
        delta=a.sum(0)*ns[~target].sum()-b.sum(0)*ns[target].sum()
        good=np.flatnonzero(((a>0).sum(0)>=2)&(delta>0))
        codes.append(min(good,key=lambda j:(-delta[j],-len(K[j]),K[j]),default=-1))
    return np.array(codes)
def analyze(x,code):
    h=x[15:,code].reshape(5,3,7).copy()
    h[:,:,code<0]=0
    v=h*3-h.sum(1,keepdims=True)
    def total(pred):
        return v[np.arange(5)[:,None],np.arange(3),pred].sum((-2,-1))
    score=total(decan[5:])
    a=total(blocks); b=total(shifted)
    wins=[]
    for p in range(7):
        values=v[:,:,p][decan[5:]==p]
        if (values>0).sum()>=2 and values.min()>=0: wins.append(p)
    return dict(contrast=score/2,tail_blocks=int((a>=score).sum()),tail_rot=int((b>=score).sum()),wins=wins),h
def phase(cc,code,injection=0,offset=0):
    scores=np.zeros((7,7))
    for p,j in enumerate(code):
        if j<0:continue
        if K[j] in M:
            # Only when adding three novel, standalone tokens to a sign's Cc.
            fraction=(dom==(M.index(K[j])-offset)%7)*injection/(lengths+injection)
        else:
            fraction=np.array([sum(K[j] in w for w in row)/(len(row)+injection) for row in cc])
        for q in range(7):
            if q not in dom:continue # CORRECTION.md
            scores[p,q]=fraction[dom==q].mean()-fraction[dom!=q].mean()
    v=scores[np.arange(7),names].sum(1)
    return dict(contrast=float(v[0]),tail=int((v>=v[0]-1e-12).sum()),best=float(v.max()),best_mapping=names[v.argmax()].tolist())
def decision(a,b,code):
    return (a['tail_blocks']<=6 and a['tail_rot']<=12 and b['contrast']>0 and
            len({code[i] for i in set(a['wins'])&set(b['wins'])})>=2)
lengths=np.array(list(map(len,cz)))
code=learn(X)
pred=[K[j] if j>=0 else '-' for j in code]
table('forecast.tsv','index ruler group training_targets training_hits training_other forecast',
      [[p,rulers[p],pred[p],','.join(signs[k//3]+'/'+str(k%3+1) for k in np.flatnonzero(decan[:5].ravel()==p)),
        int(X[:15,j][decan[:5].ravel()==p].sum()) if j>=0 else 0,int(X[:15,j][decan[:5].ravel()!=p].sum()) if j>=0 else 0,
        ','.join(signs[5+k//3]+'/'+str(k%3+1) for k in np.flatnonzero(decan[5:].ravel()==p))] for p,j in enumerate(code)])
za,zh=analyze(X,code); ia,ih=analyze(Y,code)
report=dict(ZL=za,IT=ia,phase_ZL=phase(cz,code),phase_IT=phase(ci,code),passes=decision(za,ia,code))
print(pred,report)
(B/'result.json').write_text(json.dumps(report,indent=2)+'\n')
table('test.tsv','sign target_third index group ZL1 ZL2 ZL3 IT1 IT2 IT3 ZL_target_loci ZL_other_loci',
      [[signs[i+5],j+1,p,pred[p],*zh[i,:,p],*ih[i,:,p],*[','.join(addr for t in range(3) if (j==t)==inside for addr,words in Z[15+3*i+t] if pred[p] in parts(words)) for inside in [True,False]]] for i in range(5) for j,p in enumerate(decan[i+5])])
table('loci.tsv','sign third index address ZL_known IT_known ZL_present',
      [[signs[k//3],k%3+1,decan.ravel()[k],a,' '.join(w),' '.join(y),','.join(g for g in pred if g in parts(w))] for k in range(30) for (a,w),(_,y) in zip(Z[k],I[k])])
table('phase.tsv','sign edition ruler_index Cc_n '+' '.join(f'g{i}' for i in range(7)),
      [[signs[i],book,dom[i],len(row),*[sum(g in w for w in row) for g in pred]] for book,cc in [('ZL',cz),('IT',ci)] for i,row in enumerate(cc)])
rng=np.random.default_rng(6103)
controls=[]
for n in [0,1,2,3,5]:
    trials=[]
    for repeat in range(200):
        xp=X.copy(); yp=Y.copy()
        for k,rows in enumerate(Z):
            chosen=rng.choice([j for j,(a,w) in enumerate(rows) if a!='missing'],size=n,replace=False)
            idx=decan.ravel()[k]
            for j in chosen:
                xp[k,idx-7]+=1
                yp[k,idx-7]+=1
        c=learn(xp)
        a,_=analyze(xp,c); b,_=analyze(yp,c)
        trials.append([int(decision(a,b,c)),int((c==np.arange(len(K)-7,len(K))).sum()),a['tail_blocks'],a['tail_rot'],a['contrast']])
    assert all(t==trials[0] for t in trials)
    # Count distinct inserted words. Each is separate so the three choices
    # of neighbouring words cannot affect phase scores.
    for row in cz:rng.choice(len(row),size=3,replace=False)
    ph=phase(cz,c,3 if n else 0); false=phase(cz,c,3 if n else 0,1)
    controls.append([n,sum(t[0] for t in trials),*trials[0][1:],ph['tail'],false['tail']])
table('control.tsv','added_per_third passed_of_200 correct_codes tail_blocks tail_rot contrast tail_phase tail_phase_wrong',controls)
print(controls)
assert controls[-1][1:3]==[200,7]
assert controls[-1][-2]==1 and controls[-1][-1]>252
def any_winner(prediction):
    flags=[]
    for p in range(7):
        mask=prediction==p
        def wins(h):
            v=3*h[:,:,p]-h[:,:,p].sum(1,keepdims=True)
            scores=v[mask]
            return (scores>0).sum()>=2 and scores.min()>=0
        flags.append(wins(zh) and wins(ih))
    return any(flags)
out=[['blocks',sum(map(any_winner,blocks)),len(blocks)],['rotation',sum(map(any_winner,shifted)),len(shifted)]]
table('any_winner.tsv','method count total',out)
rng=np.random.default_rng(6104)
pool=[j for j,g in enumerate(K) if len(g)==3 and X[:15,j].sum()>=2]
available=np.zeros_like(X)
for j in pool:
    for k in range(30):
        available[k,j]=sum(a!='missing' and K[j] not in parts(w) and K[j] not in parts(y)
                          for (a,w),(_,y) in zip(Z[k],I[k]))
out=[]
for n in [1,2,3,5]:
    for false in [0,1]:
        trials=[]
        for _ in range(500):
            given=rng.choice(pool,7,replace=False)
            r=decan.copy()
            if false:
                r[5:]=shifted[rng.integers(len(shifted))]
            idx=np.arange(30),given[r.ravel()]
            delta=np.minimum(available[idx],n)
            xp=X.copy(); yp=Y.copy()
            xp[idx]+=delta; yp[idx]+=delta
            c=learn(xp)
            a,_=analyze(xp,c); b,_=analyze(yp,c)
            trials.append([int(decision(a,b,c)),int((c==given).sum()),int((c==given).all()),int(delta.sum())])
        ok,ncodes,all_ok,nadded=np.array(trials).sum(0)
        out.append([n,false,500,len(pool),ok,ncodes,all_ok,nadded])
table('noise.tsv','planned_per_third shifted_test trials pool passed codes_of_3500 all7 added_total',out)
pairs=[]
for book,rows in [('ZL',Z),('IT',I)]:
    for k in range(15,30):
        for address,w in rows[k]:
            matches=parts(w)
            if 'aii' in matches:
                pairs.append([book,address,' '.join(w),int('aiin' in matches),decan.ravel()[k]])
table('overlap.tsv','edition address known contains_aiin predicted_index',pairs)
