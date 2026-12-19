from check import *
a,b,p,k,o,d=init()
z={name(w):w for w in a}
for line in Path('groups.txt').read_text().splitlines():
    core=[z[w] for w in line.split()]
    size=len(core)
    for w in core[::-1]:
        less=[u for u in core if u!=w]
        try:
            ans,n=solve(less,600000)
            if ans is None:
                core=less
            print(name(w),n,bool(ans),flush=True)
        except Limit:
            print(name(w),'limit',flush=True)
    print('FINAL',' '.join(name(w) for w in core),flush=True)
