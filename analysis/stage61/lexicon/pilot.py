from check import *
def cores(words):
    rest=list(words)
    out=[]
    while rest:
        try:ans,n=solve(rest,60000)
        except Limit:break
        if ans is not None:break
        core=list(rest);drop=0
        for w in rest[::-1]:
            less=[u for u in core if u!=w]
            try:
                ans,n=solve(less,22000)
                if ans is None:
                    core=less
            except Limit:
                drop+=1
        print('core',len(core),drop,' '.join(name(w) for w in core),flush=True)
        out.append(core)
        rest=[w for w in rest if w not in core]
    print('left',len(rest),flush=True)
    return out
if __name__=='__main__':
    a,b,p,k,o,d=init()
    print(len(d),len(o),sum(translation(w,k) in o for w in p),flush=True)
    cores(a)
