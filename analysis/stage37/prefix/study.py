"""Prefix test. All training and parameter choices come from pilot folios only."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import math, re, sys, csv
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import iv

HEADS = {"all": [""], "bench": ["ch", "sh"], "o": ["o"], "ol": ["ol"]}
MODELS = {"all":"ARWKUZ","bench":"ARWKUZD","o":"ARWKUZD","ol":"ARWKUZMD"}
PRIMARY = {"all":"A","bench":"AD","o":"AD","ol":"AMD"}
LEVEL = .05 / sum(map(len,PRIMARY.values()))
SEED = 370817

def corpus(book="ZL", join=False, pilot=True):
    data=[]
    for r in iv.read(book,join):
        f = re.split("[rv]",r.p)[0]
        if r.kind!="P0" or (int(sha256(("pr37-"+f).encode()).hexdigest(),16)%3==0)!=pilot:
            continue
        for i,w in enumerate(r.words):
            if not w: continue
            p = ("P" if r.start else "L") if i==0 else ("F" if r.start else "I")
            data.append((f,r.name,r.lang,p,w))
    return data

def gallows(x):
    return int(any(t in "ktpf" for t in x))

def take(data,h,m,where="P"):
    # U = pf at the target position (only used in pilot for training).
    head,pre,pp={
        "A":(h,"","FI"), "B":(h,"","L"), "R":(h,"kt","FI"),
        "W":(h,"pf","FI"), "K":(h,"kt","P"), "U":(h,"pf",where),
        "D":("","","FI"), "M":("l","","FI"), "Z":(h,"","FI")
    }[m]
    i=int(bool(pre))
    for f,n,L,p,w in data:
        if p not in pp or (pre and w[0] not in pre) or not w[i:].startswith(head):
            continue
        x=w[i+len(head):]
        if x and (m!="Z" or not gallows(x)):
            yield f,n,L,w,x,h

def samples(data,arm,m="U",where="P"):
    return [t for h in HEADS[arm] for t in take(data,h,m,where)]

def bucket(x):
    return min(5,len(x))

def reservoir(train,Q,m):
    """Match X on head H, then language and length. Back off for small pools."""
    banks={}
    byhead={h:list(take(train,h,m)) for h in set(q[-1] for q in Q)}
    for _,_,L,_,x,h in Q:
        if (L,h,bucket(x)) in banks:continue
        for same,bins in [(True,True),(False,True),(True,False),(False,False)]:
            pool=[u for _,_,l,_,u,_ in byhead[h] if (not same or l==L) and
                  (not bins or bucket(u)==bucket(x))]
            if len(pool)>=10:break
        if not pool:raise RuntimeError("empty reservoir",h,m)
        banks[L,h,bucket(x)]=np.mean(list(map(gallows,pool)))
    return np.array([banks[l,h,bucket(x)] for _,_,l,_,x,h in Q])

def cdf_table(a):
    """Row k = CDF for k smallest Bernoulli probabilities, least restrictive subset."""
    n=len(a)
    out=np.ones((n+1,n+1))
    b=np.zeros(n+1)
    b[0]=1.
    for i,p in enumerate(sorted(a),1):
        b[1:i+1]=(1-p)*b[1:i+1]+p*b[:i]
        b[0]*=1-p
        out[i,:]=np.cumsum(b)
    return out

def summary(a,y):
    probs=cdf_table(a)[:,y]
    upper=np.flatnonzero(probs>=LEVEL).max()
    return f"E={a.sum():6.2f} pAll={probs[-1]:.3g} pHalf={probs[(len(a)+1)//2]:.3g} max={upper}/{len(a)}"

class LM:
    """Trigram chain on X (positive length), shrink towards a common pilot chain."""
    def __init__(self,X):
        self.c=defaultdict(Counter)
        self.n=0
        for x in X:
            self.n+=1
            u="^^"
            for z in x+"$":
                self.c[u][z]+=1
                u=u[1]+z

    def score(self,x,base):
        u="^^"
        bits=0
        for z in x+"$":
            c,b=self.c[u],base.c[u]
            size=19 if u=="^^" else 20
            p=(b[z]+.1)/(b.total()+.1*size)
            bits+=math.log2((c[z]+10*p)/(c.total()+10))
            u=u[1]+z
        return bits

def scores(train,Q,models):
    base=LM(w for f,n,l,p,w in train if p in "FI")
    chains={(h,m):LM(x for _,_,_,_,x,_ in take(train,h,m))
            for h in set(q[-1] for q in Q) for m in models}
    return np.array([[chains[h,m].score(x,base) for m in models] for *_,x,h in Q])

def show(models,S):
    return " ".join(f"{m}={x:.3f}" for m,x in zip(models,-np.mean(S,axis=0)))

def positive(train):
    # Generate artificial p + w, p + w[1:] from k/t, or keep interior pf forms.
    # Held-out folio folds WITHIN the pilot. Only the residual X affects the score.
    for arm,models in MODELS.items():
        out=defaultdict(list)
        for i in range(3):
            fit=[q for q in train if int(q[0][1:])%3!=i]
            test=[q for q in train if int(q[0][1:])%3==i]
            for m in ("ARWU" if arm=="all" else "ARWUD"):
                Q=samples(test,arm,m)
                if Q:out[m].extend(scores(fit,Q,models))
        print("CV",arm)
        for m,v in out.items():
            print(m,len(v),show(models,v),"best",models[np.argmax(np.mean(v,axis=0))])
    rng=np.random.default_rng(SEED)
    for arm,models in PRIMARY.items():
        Q=samples(train,arm)
        for m in models:
            a=reservoir(train,Q,m)
            y=sum(gallows(q[4]) for q in Q)
            table=cdf_table(a)
            print("pilot",arm,m,"observed",y,summary(a,y))
            # Matched controlled draws. For 100% and worst half, test the corresponding null.
            k=(len(Q)+1)//2
            for name,b in [("null",a),("half",np.sort(a)[:k]),("R",reservoir(train,Q,"R")),("W",reservoir(train,Q,"W"))]:
                counts=(rng.random((10000,len(b)))<b).sum(axis=1)
                print("  simulated",name,"reject_full=%.4f"%np.mean(table[-1,counts]<LEVEL),
                      "reject_half=%.4f"%np.mean(table[k,counts]<LEVEL))

def intervals(Q,S,models,a):
    # Block bootstrap over folios, keeping all starts of each sampled folio.
    F=sorted(set(q[0] for q in Q))
    mask=np.array([[int(q[0]==f) for q in Q] for f in F])
    weights=np.random.default_rng(SEED).multinomial(len(F),[1/len(F)]*len(F),size=20000)
    total=weights@mask.sum(axis=1)
    observed=np.array([gallows(q[4]) for q in Q])
    for name,p in (("all",a),("half-adverse",None)):
        if p is None:
            # Sort slots by p. Give the cheapest half of the resampled slots to A.
            order=np.argsort(a)
            counts=(weights@mask)[:,order]
            remaining=(total[:,None]+1)//2 - (np.cumsum(counts,axis=1)-counts)
            exp=np.maximum(0,np.minimum(counts,remaining))@a[order]
        else:
            exp=weights@(mask@a)
        lo,hi=np.quantile((exp-weights@(mask@observed))/total,[.025,.975])
        print(f"  bootstrap (E-Y)/N A-{name} [{lo:+.3f},{hi:+.3f}]")
    mu=(weights@(mask@S))/total[:,None]
    for a,b in [("A",m) for m in models if m!="A"]+[("U","K"),("U","R"),("U","W"),("U","Z")]:
        i,j=models.index(a),models.index(b)
        lo,hi=np.quantile(mu[:,i]-mu[:,j],[.025,.975])
        print(f"  {a}-{b} {np.mean(S[:,i]-S[:,j]):+.3f} [{lo:+.3f},{hi:+.3f}]")

def test(train,data,label,detail):
    print("\n",label)
    for where in ("P","L","F","I"):
        for arm,models in MODELS.items():
            if where!="P" and arm!="all":continue
            Q=samples(data,arm,where=where)
            if not Q:continue
            y=sum(gallows(q[4]) for q in Q)
            S=scores(train,Q,models)
            print(where,arm,"n",len(Q),"folios",len(set(q[0]for q in Q)),
                  "g",y,"p/f",dict(Counter(q[3][0]for q in Q)),show(models,S))
            for m in PRIMARY[arm]:
                a=reservoir(train,Q,m)
                print(" ",m,summary(a,y))
            if not detail or where!="P":continue
            print("  training",[(h,m,len(list(take(train,h,m))))for h in HEADS[arm]for m in models])
            for m in ("R","W","B"):
                print("  alternative",m,"E=%.2f"%reservoir(train,Q,m).sum())
            # Two stability checks. In the first one, at most one start is used per folio.
            one=list({q[0]:q for q in reversed(Q)}.values())
            print("  first per folio g",sum(gallows(q[4])for q in one),
                  summary(reservoir(train,one,"A"),sum(gallows(q[4])for q in one)))
            print("  using held-out interiors only",summary(reservoir(data,Q,"A"),y))
            intervals(Q,S,models,reservoir(train,Q,"A"))
            counts=Counter(w for f,n,l,p,w in train if p in "FI")
            with (HERE/(arm+".tsv")).open("w") as file:
                writer=csv.writer(file,delimiter="\t",lineterminator="\n")
                writer.writerow(["locus","lang","word","H","X","gallows","pilot_HX","pilot_kHX_or_tHX","pilot_word","pilot_X","pilot_lX"]+["bits_"+m for m in models])
                for (_,name,L,w,x,h),v in zip(Q,S):
                    writer.writerow([name,L,w,h,x,gallows(x),counts[h+x],counts["k"+h+x]+counts["t"+h+x],counts[w],counts[x],counts["l"+x]]+[f"{-z:.4f}" for z in v])

if __name__=="__main__":
    if sys.argv[1:] not in (["pilot"],["test"]):raise SystemExit("use pilot or test")
    train=corpus()
    print("pilot",len(set(q[0] for q in train)),"folios",Counter(q[3] for q in train),"alpha",LEVEL)
    if sys.argv[1]=="pilot":
        positive(train)
    else:
        for book,join in (("ZL",False),("ZL",True),("IT",False)):
            data=corpus(book,join,False)
            print("test",len(set(q[0] for q in data)),"folios",Counter(q[3]for q in data))
            test(train,data,book+(" joined" if join else ""),book=="ZL" and not join)
