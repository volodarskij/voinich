"""Refine lower bounds by grouping all obligatory words of each root."""
from shared import *
from functools import lru_cache
NEED={'B':2,'F':1,'D':2,'J':3,'E':6,'A':20}

def patterns(a,v):
    y,d,b,f,g=v
    out={'A':(('',),tuple(a)), 'E':(('',),tuple(v))}
    for kind,links in [('J',()),('D',(d,)),('B',(d,b)),('F',(d,f))]:
        cuts=[y[:len(y)-len(t)] for t in links if y.endswith(t)]
        m=max(cuts,key=len,default='')
        stems=[m]
        for t in links:
            if t.endswith(y):stems.append(m+t[:len(t)-len(y)])
            elif y.endswith(t):
                x=y[:len(y)-len(t)]
                if not m.endswith(x):return None
                stems.append(m[:-len(x)])
            else:return None
            assert stems[-1]+y==m+t
        w=[m+s for s in (*a,d,b,f,g)]
        w.extend(p+s for p in stems[1:] for s in a if s!=y)
        out[kind]=(tuple(stems),tuple(w))
    assert sum(NEED[k]*len(row[1]) for k,row in out.items())==234
    return out

class Library:
    def __init__(self,c):
        self.c=c
        self.v=defaultdict(list)
        cnt=Counter()
        for w in c:
            for j in range(len(w)+1):cnt[w[:j]]+=1
        self.starts=sorted(cnt,key=lambda s:(-cnt[s],s))
        self.ix={s:i for i,s in enumerate(self.starts)}
        for w in c:
            for j in range(len(w)+1):self.v[w[j:]].append(self.ix[w[:j]])
    @lru_cache(maxsize=1800)
    def mask(self,s):
        idx=self.v.get(s,())
        if not idx:return 0
        z=bytearray(1+max(idx)//8)
        for i in idx:z[i//8]|=1<<(i%8)
        return int.from_bytes(z,'little')
    def costs(self,forms,cap):
        # Mask h[j] holds the starts missing exactly j mandatory words in
        # this bundle. For j==len(forms) there are also unlimited unseen starts.
        count=len(forms)
        h=[(1<<len(self.starts))-1]+[0]*min(cap,count)
        for i,s in enumerate(sorted(forms,key=lambda s:len(self.v.get(s,())))):
            m=self.mask(s)
            for k in range(min(i+1,len(h)-1),0,-1):
                h[k]=(h[k]&m)|(h[k-1]&~m)
            h[0]&=m
        return h[:count]
    def candidates(self,pat,cap,n,empty=True):
        heads,forms=pat
        masks=self.costs(forms,cap)
        if not empty and '' in heads:
            masks=[m&~(1<<self.ix['']) for m in masks]
        best=[]
        for cost,m in enumerate(masks):
            best.extend([cost]*min(n-len(best),m.bit_count()))
            if len(best)==n:break
        best.extend([len(forms)]*(n-len(best)))
        return sum(best),masks

def analyze(lib,row,cap,distinct=False,empty=True,search=False,collect=None):
    a=tuple('' if s=='#' else s for s in row[1:6])
    v=tuple('' if s=='#' else s for s in row[6:])
    if not empty and '' in a+v:return 999,None
    pat=patterns(a,v)
    if pat is None:return 999,None
    if distinct and any(len(set(w))<len(w) for p,w in pat.values()):return 999,None
    groups={};floor=0
    for name in NEED:
        floor0,masks=lib.candidates(pat[name],cap-floor,NEED[name],empty)
        groups[name]=(floor0,masks)
        floor+=floor0
        if floor>cap:return floor,None
    floor=max(int(row[0]),floor)
    if not search or floor>cap:return floor,None
    order=['B','F','D','J','E','A']
    # Unattested stems may be required when a whole row is missing.
    # Such witnesses can be represented by fresh, mutually distinct tokens.
    # For B,F,D even the shortest bundle has >9 forms, hence cannot disappear.
    assert cap<=9
    choices={}
    for name in order:
        ph,forms=pat[name]
        options=[]
        total,vs=groups[name]
        maxcost=cap-sum(groups[n][0] for n in order if n!=name)
        for cost,m in enumerate(vs):
            if cost>maxcost:break
            for i in bitindex(m):
                options.append((cost,lib.starts[i]))
        if len(forms)<=maxcost:
            for j in range(NEED[name]):options.append((len(forms),'@'+name+str(j)+'@'))
        choices[name]=options
    # A and E roots missing every word are covered above. A J root has no
    # extensions. Only it can be completely absent at cost 9.
    picked=[];usedp=set();usedw=set()
    def solve_group(g,offset,count,remaining):
        if g==len(order):return list(picked)
        name=order[g]
        if count==NEED[name]:
            ans=solve_group(g+1,0,0,remaining)
            if name=='D' and collect is not None:
                if ans:collect.append(ans)
                return
            return ans
        tail=sum(groups[n][0] for n in order[g+1:])
        ph,forms=pat[name]
        opts=choices[name]
        if len(opts)-offset<NEED[name]-count:return
        for j in range(offset,len(opts)):
            val,t=opts[j]
            if val*(NEED[name]-count)+tail>remaining:break
            pp={t+s for s in ph}
            if pp&usedp:continue
            ww={t+s for s in forms} if distinct else set()
            if ww&usedw:continue
            usedp.update(pp);usedw.update(ww);picked.append((name,val,t))
            ret=solve_group(g,j+1,count+1,remaining-val)
            if ret:return ret
            picked.pop();usedp.difference_update(pp);usedw.difference_update(ww)
    ans=solve_group(0,0,0,cap)
    if ans:
        words=[t+s for name,val,t in ans for s in pat[name][1]]
        roots=[t+s for name,val,t in ans for s in pat[name][0]]
        assert len(roots)==len(set(roots))==42
        assert len(words)==234 and (not distinct or len(set(words))==234)
        assert sum(w not in lib.c for w in words)==sum(val for name,val,t in ans)<=cap
    return floor,ans

def scan(lib,rows,cap,distinct=False,empty=True):
    floors=Counter();survivors=[]
    for row in rows:
        if int(row[0])>cap:continue
        n,_=analyze(lib,row,cap,distinct,empty)
        if n>cap:continue
        survivors.append((n,row));floors[n]+=1
    print('floor',cap,distinct,empty,floors,flush=True)
    for k in range(min(floors,default=cap+1),cap+1):
        for n,row in sorted(survivors):
            if n>k:break
            score,ans=analyze(lib,row,k,distinct,empty,True)
            if ans:
                print('witness',k,row,ans[:8],flush=True)
                return k,row,ans
    print('no solutions through',cap,flush=True)
    return cap+1,None,None
if __name__=='__main__':
    lib=Library(next(c for name,c in bank() if name=='LatinAll'))
    rows=list(csv.reader(Path(sys.argv[1]).open(),delimiter='\t'))[1:]
    for empty in (True,False):
        for distinct in (False,True):
            scan(lib,rows,int(sys.argv[2]),distinct,empty)
