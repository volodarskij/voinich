"""Resample continuation patterns from one-edit windows without i in their endpoints."""
import sys
sys.dont_write_bytecode=True
from extra import *

def frames(rows):
    controls=[]
    target=[]
    idx=0
    for r in rows:
        mask=[]; indices=[]
        for w in r.words:
            m=FAMILY.fullmatch(w)
            mask.append(m[1]+'#n' if m else w)
            indices.append(idx if m else -1)
            idx+=int(m is not None)
        for i in range(len(r.words)-5):
            if not all(r.words[i:i+6]):continue
            x,b,c,y,v,w=r.words[i:i+6]
            h=dict(p=r.p,name=r.name,n=i+1,a=indices[i],z=indices[i+3],
                   prefix=mask[i][:-2],ws=r.words[i:i+6],cuts=r.cuts[i:i+5],
                   template=b==v and c!=w and c[0]==w[0],edit=edits(x,y))
            if indices[i]>=0 and mask[i]==mask[i+3]:target.append(h)
            elif 'i' not in x+y and h['edit']:controls.append(h)
    return controls,target

def compute(A,cs,ts,pairs):
    # Count the number of eligible S positions in each simulated manuscript.
    # Integrate over the resampled context rather than using another random draw.
    B=defaultdict(list)
    for h in pairs:
        if h['kind']=='B': B[tuple(h['masks'])].append(h)
    trial=np.zeros(A.shape[1],dtype=np.int16)
    supported=np.zeros_like(trial)
    for h in ts:
        ok=(delta(h,A)!=0)
        allow=np.zeros(A.shape[1],dtype=bool)
        for group in B.values():
            if group[0]['prefix']!=h['prefix']:continue
            for r,s in itertools.combinations(group,2):
                if r['p']==s['p']:continue
                def match(q):return (A[h['a']]==A[q['a']])&(A[h['z']]==A[q['z']])
                allow|=match(r)&match(s)&equal_both(r,1,s,1,A)
        trial+=ok
        supported+=allow&ok
    got=sum(h['template'] for h in cs)
    q=got/len(cs)
    # Wilson interval only a descriptive scale when treating samples as independent.
    z=1.96; n=len(cs)
    a=q+z*z/(2*n)
    b=z*((q*(1-q)+z*z/(4*n))/n)**0.5
    low,high=[(a+c)/(1+z*z/n) for c in (-b,b)]
    def test(v):
        def rate(p):return float((1-(1-p)**v[1:]).mean())
        return dict(obs_candidates=int(v[0]),mean_candidates=float(v[1:].mean()),
                    chance=rate(q),upper_bound=min(1.,q*float(v[1:].mean())),
                    sensitivity=[rate(low),rate(high)])
    return dict(control_n=len(cs),control_S=got,q=q,range=[low,high],
                target_n=len(ts),S=test(trial),joint=test(supported))

def main():
    report={}
    for j,book in enumerate(['ZL','IT']):
        rows=iv.read(book)
        toks,pairs=prep(rows)
        obs=np.array([t[0] for t in toks])
        probes=broad(rows)
        probs,pars=background(toks,max(obs))
        cs,ts=frames(rows)
        out=report[book]={}
        with open(HERE/(book+'_frames.tsv'),'w') as fout:
            w=csv.writer(fout,delimiter='\t',lineterminator='\n')
            w.writerow(['group','row','offset_1','edit','S','window','cuts'])
            for group,frameset in [('control',cs),('strokes',ts)]:
                for h in frameset:
                    w.writerow([group,h['name'],h['n'],h['edit'],int(h['template']),
                                ' '.join(h['ws']),''.join(h['cuts'])])
        for i,m in enumerate(['C1','C0']):
            A=draw(toks,probs,pars,m,BASE+2*j+i)
            strict=lambda hs:[h for h in hs if set(h['cuts'])=={'.'}]
            out[m]=dict(primary=compute(A,cs,ts,pairs),
                         add_drop=compute(A,[h for h in cs if h['edit'][0] in '+-'],ts,pairs),
                         stops=compute(A,strict(cs),strict(ts),strict(pairs)))
            del A
    (HERE/'context.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':main()
