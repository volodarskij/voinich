from check import *
a,b,p,k,o,d=init()
freq=co.Counter(x for w in a for x in set(w))
for j in (1,2,3):
    rest=list(a)
    out=[]
    while rest:
        try:ans,n=solve(rest,20000)
        except Limit:break
        if ans is not None:break
        core=list(rest)
        def prio(w):
            if j==1:return max(sum(1 for u in core if x in u) for x in w)**-1+min(sum(1 for u in core if x in u) for x in w)
            if j==2:return sum(len(set(u)&set(w))**3 for u in core if u!=w)
            return len(w)
        order=sorted(rest,key=prio)
        for w in order:
            less=[u for u in core if u!=w]
            try:
                ans,n=solve(less,8000)
                if ans is None:
                    core=less
            except Limit:pass
        print(j,len(core),' '.join(name(w) for w in core),flush=True)
        out.append(core)
        rest=[w for w in rest if w not in core]
