from resolve import *
def paths(lib,rows,cap,distinct,empty):
    options=[]
    for row in rows:
        if int(row[0])>cap:continue
        sol=[]
        analyze(lib,row,cap,distinct,empty,True,sol)
        for ans in sol:
            a=tuple('' if s=='#' else s for s in row[1:6])
            v=tuple('' if s=='#' else s for s in row[6:])
            pat=patterns(a,v)
            words=[t+s for name,val,t in ans for s in pat[name][1]]
            roots=[t+s for name,val,t in ans for s in pat[name][0]]
            assert len(roots)==len(set(roots))==42
            assert len(words)==234 and (not distinct or len(set(words))==234)
            assert sum(w not in lib.c for w in words)==sum(val for name,val,t in ans)==cap
            options.append((a,v,tuple((name,val,t) for name,val,t in ans)))
    return options
