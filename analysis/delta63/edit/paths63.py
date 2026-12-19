"""Generate deterministic comparisons between two written groups. A value None breaks a stream."""
from collections import Counter,defaultdict
from functools import lru_cache
import sys,re,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'plain62'))
from paths import compact
@lru_cache(maxsize=24000)
def shell(w):
    s=compact(w)
    return re.sub('i+n','N',re.sub('e+','E',s.replace('E','H').replace('F','H').translate(
       str.maketrans({**{x:'K' for x in 'ktpf'},**{x:'HK' for x in 'ABCD'},**{x:'L' for x in 'lrm'}}))))
@lru_cache(maxsize=150000)
def lcs(a,b):
    # Levenshtein edits. If several optimal paths exist use diagonal, then delete, then insert.
    n,m=len(a),len(b)
    dp=[list(range(m+1))]
    for i,x in enumerate(a):
        row=[i+1];old=dp[-1]
        for j,y in enumerate(b):
            row.append(min(old[j]+(x!=y),old[j+1]+1,row[j]+1))
        dp.append(row)
    i,j=n,m;route=[]
    while i or j:
        if i and j and dp[i][j]==dp[i-1][j-1]+(a[i-1]!=b[j-1]):
            i-=1;j-=1;route.append((a[i],b[j],i,j))
        elif i and dp[i][j]==dp[i-1][j]+1:i-=1;route.append((a[i],'',i,j))
        else:j-=1;route.append(('',b[j],i,j))
    return dp[n][m],tuple(reversed(route))
def common(a,b):
    i=0
    while i<min(len(a),len(b)) and a[i]==b[i]:i+=1
    return i
def pairings(rows):
    # Each record is (source, destination, gap). None marks a hard break.
    out=[(i,j,w) for i,l in enumerate(rows) for j,w in enumerate(l)]
    words=[t[-1] for t in out]
    for lag in (1,2,3,4,5,7,9,13):
        yield 'lag'+str(lag),[(words[k-lag],v,lag) if words[k-lag] and v else None for k,v in enumerate(words) if k>=lag]
    for start in range(2):
        yield 'pairs'+str(start),[(u,v,1) if u and v else None for u,v in zip(words[start::2],words[start+1::2])]
        yield 'rowpairs'+str(start),[(u,v,1) if u and v else None for l in rows for u,v in zip(l[start::2],l[start+1::2])]
    for k in (1,2,3):
        yield 'row'+str(k),[(l[j-k],w,k) if l[j-k] and w else None for l in rows for j,w in enumerate(l) if j>=k]
    for form,fn in [('left',lambda j,n,m:j),('right',lambda j,n,m:j-n+m),
                    ('prev',lambda j,n,m:j-1),('next',lambda j,n,m:j+1),
                    ('ratio',lambda j,n,m:int((j+0.5)*m/n))]:
        for shift in ([0,1,2] if form=='left' else [0]):
            channel=[]
            for i,j,w in out:
                if i==0:continue
                if shift and i%2!=shift-1:continue
                prev=rows[i-1];col=fn(j,len(rows[i]),len(prev))
                if 0<=col<len(prev):
                    channel.append((prev[col],w,abs(j-col)) if w and prev[col] else None)
            yield 'vertical.'+form+str(shift),channel
    for name in ('near','sameSize','prefix','suffix','mostSame'):
        chans=defaultdict(list)
        for k,w in enumerate(words):
            if k==0 or not w:continue
            opts=[]
            for gap in range(1,min(16,k)+1):
                u=words[k-gap]
                if not u:break
                if name=='sameSize' and len(u)!=len(w):continue
                if name=='near':rank=lcs(u,w)[0]
                elif name=='prefix':rank=-common(u,w)
                elif name=='suffix':rank=-common(u[::-1],w[::-1])
                elif name=='mostSame':rank=lcs(u,w)[0]-max(len(w),len(u))
                else:rank=0
                opts.append((rank,gap,u))
            for cutoff in ([2,4,8,16] if name=='near' else [4,16]):
                best=min((e for e in opts if e[1]<=cutoff),default=None)
                if best:chans[cutoff].append((best[-1],w,best[1]))
        for cutoff,seq in chans.items():yield name+str(cutoff),seq
    for typ,tag in [('shell',shell),('edge',lambda s:s[0]+s[-1]),('first',lambda s:s[0]),('last',lambda s:s[-1]),('interior',lambda s:s[1:-1]),('strip',lambda s:re.sub('^[qod]+|[ym]+$','',s))]:
        prev={};seq=[]
        for i,w in enumerate(words):
            if not w:continue
            z=tag(w)
            if z in prev:
                j=prev[z];seq.append((words[j],w,i-j))
            prev[z]=i
        yield 'same.'+typ,seq
    for offset in (0,1):
        for below in (0,1):
            pairs=[]
            for l in rows:
                for j in range(len(l)//2):
                    a=l[j];b=l[-j-1]
                    if (below and j%2)^offset:a,b=b,a
                    pairs.append((a,b,len(l)-2*j-1) if a and b else None)
            yield 'mirror'+str(offset)+str(below),pairs
def describe(u,v,d):
    same=(u==v)
    pre=common(u,v);suffix=common(u[::-1],v[::-1])
    nex=max(pre,len(v)-suffix)
    cost,edit=lcs(u,v)
    insert=''.join(b for a,b,i,j in edit if not a)
    delete=''.join(a for a,b,i,j in edit if not b)
    new=''.join(b for a,b,i,j in edit if a!=b)
    old=''.join(a for a,b,i,j in edit if a!=b)
    changed=[(a,b,i,j) for a,b,i,j in edit if a!=b]
    rev=lcs(u[::-1],v[::-1])[1]
    add=''.join(b for a,b,i,j in rev[::-1] if a!=b)
    drop=''.join(a for a,b,i,j in rev[::-1] if a!=b)
    kept=''.join(a for a,b,i,j in edit if a==b)
    swap=''.join(b for a,b,i,j in changed if a and b)
    prev=''.join(a for a,b,i,j in changed if a and b)
    op=[(a,b) for a,b,i,j in changed]
    coords=[j for a,b,i,j in changed]
    signature=''.join('+' if not a else '-' if not b else '*' if a!=b else '=' for a,b,i,j in edit)
    sigpos=''.join('1' if a!=b else '0' for a,b,i,j in edit)
    data={'new':new,'old':old,'revalign':add,'delrev':drop,'kept':kept,
          'put':insert,'take':delete,'replace':swap,'replaced':prev,
          'leado':new[:1],'last':new[-1:],'edge':old[:1]+new[:1],
          'pairs':op,'at':coords,'cost':[cost],'lag':[d],
          'pref':[pre],'suff':[suffix],'len':[len(v)-len(u)],
          'lens':[(len(u),len(v))],'pref_suff':[(pre,suffix)],
          'ed_region':v[pre:nex],'remainder':v[pre:],
          'inverse_remainder':v[:len(v)-suffix],
          'residual': ''.join(c for c in v if c not in u),
          'right':v[pre:pre+1],'rightmost':v[-1-suffix:len(v)-suffix] if suffix<len(v) else '',
          'firstpair':[(u[pre:pre+1],v[pre:pre+1])],
          'count_all':[signature],'occupied':[sigpos],'ops_after':[new] if new else [],
          'delta':[(old,new)],'zero':[new[0] if new else '-']}
    if 1<=cost<=2:
        data.update({'small':new,'before':old,'posSmall':coords,'opSmall':op,'pairSmall':[(old,new)]})
    if cost==1:
        data.update({'oneNew':new,'oneOld':old,'onePair':op,'onePos':coords,'oneKind':[signature.replace('=','')]})
    return data
def streams(pairs,long=False):
    channels=defaultdict(list)
    for pair in pairs:
        if pair is None:
            if not long:
                for out in channels.values():
                    if out and out[-1]!=None:out.append(None)
            continue
        a,b,d=pair
        for key,piece in describe(a,b,d).items():
            if long and key not in ('small','before','posSmall','opSmall','pairSmall','oneNew','oneOld','onePair','onePos','oneKind','put','take','replace','replaced'):continue
            channels[key].extend(piece)
    return channels
def make_paths(lines,vertical_order='both'):
    for join in (0,1):
        base=[[compact(w) if join else w for w in line] for line in lines]
        for rev in (0,1):
            rows=[l[::-1] for l in base[::-1]] if rev else base
            lead=('C.' if join else 'E.')+('r.' if rev else 'f.')
            for method,seq in pairings(rows):
                if not seq:continue
                yield lead+method,seq
