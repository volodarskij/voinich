"""Exploratory controls decided after seeing result.json. See EXTENSION.md."""
import sys
sys.dont_write_bytecode=True
from model import *

def exchange(rows,toks,rng,multi):
    y=np.array([t[0] for t in toks],dtype=np.int8)
    A=np.broadcast_to(y[:,None],(len(y),N+1)).copy()
    components=defaultdict(list)
    for k,t in enumerate(toks):
        root=k
        while toks[root][6]>=0: root=toks[root][6]
        components[root].append(k)
    switched=set()
    for c in components.values():
        vals=np.unique(y[c])
        if len(vals)!=2 or (len(c)>2 and not multi): continue
        swap=rng.integers(2,size=N,dtype=bool)
        for k in c:
            A[k,1:][swap]=vals[0] if y[k]==vals[1] else vals[1]
            switched.add(k)
    # Adjacent repeats with 2 distinct labels retain their sameness/change.
    for i,t in enumerate(toks):
        if t[6]>=0: assert np.all((A[t[6]]==A[i])==(y[t[6]]==y[i]))
    return A,switched

def edits(a,b):
    if a==b or abs(len(a)-len(b))>1: return None
    if len(a)==len(b):
        dif=[(x,y) for x,y in zip(a,b) if x!=y]
        return '>'.join(dif[0]) if len(dif)==1 else None
    longer,shorter,sign=(b,a,'+') if len(b)>len(a) else (a,b,'-')
    for i in range(len(longer)):
        if longer[:i]+longer[i+1:]==shorter: return sign+longer[i]
    return None

def broad(rows):
    pairs=[]
    k=0
    for r in rows:
        mask=[]; indices=[]
        for w in r.words:
            m=FAMILY.fullmatch(w)
            mask.append(m[1]+'#n' if m else w)
            indices.append(k if m else -1)
            k+=int(m is not None)
        for i,a in enumerate(r.words):
            if not a: continue
            for d in range(2,6):
                j=i+d
                if j>=len(r.words) or not all(r.words[i:j+1]): break
                b=r.words[j]
                if indices[i]>=0 and mask[i]==mask[j]:
                    kind='strokes'
                elif 'i' not in a+b and edits(a,b):
                    kind='control'
                else: continue
                def add(shape,end):
                    pairs.append(dict(group=kind,kind=shape,gap=d,name=r.name,p=r.p,n=i+1,
                                 a=indices[i],z=indices[j],prefix=mask[i][:-2],
                                 first=a,last=b,edit=edits(a,b),
                                 ws=r.words[i:end],ids=indices[i:end],masks=mask[i:end],
                                 cuts=r.cuts[i:end-1],part=split(r.p)))
                add('B',j+1)
                if d>=3 and j+1<len(mask) and mask[i+1]==mask[j+1]:
                    add('E',j+2)
                    if j+2<len(mask) and mask[j+2] and r.words[i+2][0]==r.words[j+2][0]:
                        add('S',j+3)
    return pairs

def joint_wide(pairs,A):
    B=defaultdict(list); S=defaultdict(list)
    for h in pairs:
        if h['group']!='strokes': continue
        if h['kind']=='B': B[tuple(h['masks'])].append(h)
        if h['kind']=='S': S[h['prefix']].append(h)
    hit=np.zeros(A.shape[1],dtype=bool)
    for bs in B.values():
        for r,s in itertools.combinations(bs,2):
            if r['p']==s['p']: continue
            def match(q): return (A[r['a']]==A[q['a']]) & (A[r['z']]==A[q['z']])
            ok=(delta(r,A)!=0) & match(s)
            for i in range(1,r['gap']): ok &= equal_both(r,i,s,i,A)
            for h in S[r['prefix']]:
                d=h['gap']
                hit |= ok & match(h) & equal_both(h,1,h,d+1,A) & np.logical_not(equal_both(h,2,h,d+2,A))
    return dict(S_slots=sum(map(len,S.values())),B_slots=sum(map(len,B.values())),
                obs=int(hit[0]), count=int(hit[1:].sum()),freq=float(hit[1:].mean()))

def controls(pairs,book):
    good=[]
    for h in pairs:
        d=h['gap'];w=h['ws']
        if h['group']!='control': continue
        if h['kind']!='B' and w[1]!=w[1+d]: continue
        if h['kind']=='S' and w[2]==w[2+d]: continue
        good.append(h)
    with open(HERE/(book+'_controls.tsv'),'w') as fout:
        t=csv.writer(fout,delimiter='\t',lineterminator='\n')
        t.writerow(['kind','gap','part','row','offset_1','edit','window','cuts'])
        for h in good:
            t.writerow([h['kind'],h['gap'],h['part'],h['name'],h['n'],h['edit'],
                        ' '.join(h['ws']),''.join(h['cuts'])])
    ans={}
    for wide in [False,True]:
        sub=[h for h in good if wide or h['gap']==(2 if h['kind']=='B' else 3)]
        B=[h for h in sub if h['kind']=='B']
        E=[h for h in sub if h['kind']=='E']
        S=[h for h in sub if h['kind']=='S']
        def ee(a,b):
            return re.sub('e+','@',a)==re.sub('e+','@',b)
        edit_b,exact_b=defaultdict(set),defaultdict(set)
        for h in B:
            u=tuple(h['ws'][1:-1])
            edit_b[h['edit'],u].add(h['p'])
            exact_b[(h['first'],h['last']),u].add(h['p'])
        def overlap(bs,ss):
            repeated={z for (z,u),ps in bs.items() if len(ps)>=2}
            return sorted(ss & repeated)
        ans['wide' if wide else 'original']=dict(n_B=len(B),n_E=len(E),n_S=len(S),
                  e_direction=dict(Counter(h['edit'] for h in B if ee(h['first'],h['last']))),
                  edit_both=overlap(edit_b,{h['edit'] for h in S}),
                  exact_both=overlap(exact_b,{(h['first'],h['last']) for h in S}),
                  S=[h['name']+' '+' '.join(h['ws']) for h in S])
    return ans

def main():
    report={}
    for j,book in enumerate(['ZL','IT']):
        rows=iv.read(book)
        toks,pairs=prep(rows)
        obs=np.array([t[0] for t in toks])
        probes=broad(rows)
        probs,pars=background(toks,max(obs))
        out=report[book]={'controls':controls(probes,book)}
        for i,m in enumerate(['C1','C0','C2','C3']):
            seed=BASE+2*j+i if i<2 else BASE+100+2*j+i
            entry=out[m]=dict(seed=seed)
            if i<2: A=draw(toks,probs,pars,m,seed)
            else:
                A,switched=exchange(rows,toks,np.random.default_rng(seed),m=='C3')
                entry.update(describe(pairs,A))
                entry['mobile']=[(r['name'],r['n'],r['a'] in switched and r['z'] in switched)
                                   for r in pairs if r['kind']=='S' or
                                   (r['kind']=='B' and r['prefix']=='da' and r['ws'][1]=='dy')]
            entry['wide']=joint_wide(probes,A)
            assert entry['wide']['obs']==1
            del A
    (HERE/'extra.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__': main()
