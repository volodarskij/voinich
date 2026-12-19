"""Same right context, left evidence and explicit discontinuities."""
from collections import defaultdict, Counter
from dataclasses import dataclass
from math import comb
from itertools import combinations
from functools import lru_cache
import numpy as np
from joins import META
from loci import MODES,raw,corpus,table,paragraphs,BASE


def task(w,kind='Q'):
    if kind=='E':
        if w in ('qokedy','qokeedy'):return 'qokedy',int(w=='qokeedy')
    elif w.startswith(('o','qo')):
        return w.removeprefix('q'),int(w.startswith('q'))
    return '',0


@dataclass(frozen=True)
class Case:
    pg:str
    name:str
    start:int
    length:int
    prev:str
    current:str
    stem:str
    tail:tuple
    x:int
    y:int
    edge:str
    k:str

    @property
    def id(self):return self.name+'.w'+str(self.start+1)
    @property
    def bifolio(self):return META[self.pg]['bifolio']
    @property
    def quire(self):return META[self.pg]['quire']


@lru_cache(maxsize=3)
def runs(m):
    return {k:(pg,typ,tuple(w),tuple(g)) for pg,k,typ,w,g in paragraphs(m)}


def previous(m,k):
    src=raw()[k]
    pg,typ,w,g=runs(m)[k]
    if not typ=='P0':return '',None
    prev=k.rsplit('.',1)
    if not prev[1].isdigit():return '',None
    h=prev[0]+'.'+str(int(prev[1])-1)
    if h not in runs(m):return '',None
    if '<%>' in src[m[:2]] or '<$>' in raw()[h][m[:2]]:return 'para',h
    if src[m[:2]+'_type']!='+P0' or runs(m)[h][1]!='P0':return '',None
    return 'line',h


def events(m,kind='Q',depth=0,mode='any'):
    # "both" uses agreed phrases. "same" requires that two full rows coincide.
    r=runs(m);other=runs('IT')
    for k,(pg,typ,w,g) in r.items():
        key=None
        if mode!='any' and k not in other:continue
        if mode=='same' and r[k]!=other[k]:continue
        for i,s in enumerate(w):
            stem,y=task(s,kind)
            if not stem or i+depth>=len(w):continue
            if depth and (not all(w[i+1:i+depth+1]) or g[i+1:i+depth+1]!=('.',)*depth):continue
            if i:
                edge={'.':'in',',':'uncertain','<->':'image','<~>':'other'}.get(g[i])
                prev=w[i-1]
            else:
                edge,key=previous(m,k)
                if not edge:continue
                prev=r[key][2][-1]
            if not prev:continue
            if mode!='any':
                _,t2,w2,g2=other[k]
                if not i:
                    t,u=previous('IT',k)
                    if u!=key or t!=edge or u not in other or other[u][2][-1]!=prev:continue
                    if mode=='same' and r[key]!=other[u]:continue
                    if w2[:1+depth]!=w[:1+depth] or g2[:1+depth]!=g[:1+depth]:continue
                else:
                    def locs(ws,gs):
                        return [a for a in range(1,len(ws)-depth) if ws[a-1:a+1+depth]==w[i-1:i+1+depth]
                                and gs[a:a+1+depth]==g[i:i+1+depth]]
                    if mode=='both' and (len(locs(w2,g2))!=1 or len(locs(w,g))!=1):continue
            yield Case(pg,k,i,len(w),prev,s,stem,w[i+1:i+depth+1],
                       int(prev.endswith('y')),y,edge,typ)


def blocks(cases,key):
    groups=defaultdict(list)
    for t in cases:groups[key(t)].append(t)
    return list(groups.values())


@lru_cache(maxsize=None)
def hyper(n,x,y):
    # Number of ones at the x selected positions given exactly y ones in n.
    return np.array([comb(x,j)*comb(n-x,y-j)/comb(n,y) for j in range(min(x,y)+1)])


def sign(positive,negative):
    n=positive+negative
    return sum(comb(n,j) for j in range(positive,n+1))/(2**n)


def stats(groups):
    dist=np.array([1.])
    win=loss=total=active=size=score=0
    expected=numer=denom=0.
    scores=Counter()
    for part in groups:
        n=len(part)
        x=sum(t.x for t in part);y=sum(t.y for t in part)
        if x in (0,n) or y in (0,n):continue
        a=sum(t.x*t.y for t in part)
        b=x-a;c=y-a;d=n-a-b-c
        active+=1;size+=n
        dist=np.convolve(dist,hyper(n,x,y))
        win+=a*d;loss+=b*c
        numer+=a*d/n;denom+=b*c/n
        score+=a;expected+=x*y/n
        scores[part[0].bifolio]+=a*d-b*c
    assert np.isclose(dist.sum(),1)
    assert np.isclose(expected,np.dot(np.arange(len(dist)),dist))
    up=sum(c>0 for c in scores.values())
    down=sum(c<0 for c in scores.values())
    return (len(groups),active,size,win,loss,round(win/(win+loss),6) if win+loss else '',
            round(numer/denom,5) if denom else 'inf' if numer else '',score,round(expected,5),
            f'{sum(dist[score:]):.6g}',f'{sum(dist[:score+1]):.6g}',up,down, sum(v==0 for v in scores.values()), f'{sign(up,down):.6g}')


def check():
    for n in range(2,10):
        for x in range(n+1):
            for y in range(n+1):
                obs=Counter(sum(j<x for j in s) for s in combinations(range(n),y))
                assert np.allclose([obs[j]/comb(n,y) for j in range(min(x,y)+1)],hyper(n,x,y))
    toy=[Case('f77r','a',i,6,'','', '',(),i%2,i%2,'in','P0') for i in range(6)]
    assert stats([toy])[3:5]==(9,0) and float(stats([toy])[9])==.05


def same_context():
    output=[];sample=[];details=[]
    for indicator in ['ZL','IT','both','same']:
        m='ZL' if indicator in ('both','same') else indicator
        for kind in ['Q','E']:
            for depth in (1,2,3):
                pool=[t for t in events(m,kind,depth,'any' if m==indicator else indicator) if
                      len(t.stem)>=4 and t.edge=='in']
                for exclusion in ['no77','all','noM']:
                    z=[t for t in pool if not ((exclusion=='no77' and t.pg in ('f77v','f77r')) or (exclusion=='noM' and t.quire=='M'))]
                    for level,cond in [('page','raw'),('page','edge'),('page','third'),('page','disjoint'),('bifolio','raw'),('quire','raw')]:
                        a=[t for t in z if cond!='disjoint' or all(len(task(w,kind)[0])<4 for w in t.tail)]
                        def key(t):
                            group=t.pg if level=='page' else getattr(t,level)
                            offset=t.start+depth+1==t.length
                            pos=t.start*3//t.length
                            return group,t.stem,t.tail,offset if cond in ('edge','third') else None,pos if cond=='third' else None
                        g=blocks(a,key)
                        result=list(stats(g))
                        # A stratum spanning several bifolios has no unique sign.
                        if level=='quire':result[-4:]=['']*4
                        output.append((indicator,kind,exclusion,depth,level,cond,len(a),*result))
                        if (level,cond,indicator,exclusion)!=('page','raw','both','all'):continue
                        for group in g:
                            for l,r in combinations(group,2):
                                if l.x==r.x or l.y==r.y:continue
                                if not l.x:l,r=r,l
                                sample.append((kind,depth,l.bifolio,l.pg,l.id,l.prev,l.current,r.id,r.prev,r.current,
                                   ' '.join(l.tail),l.y,int(l.name==r.name),int(l.start+depth+1==l.length and r.start+depth+1==r.length)))
    table('q_matched.tsv','mode task exclusion depth level control positions '+COLUMNS,output)
    table('q_matched_pairs.tsv','task depth bifolio page id_y prev_y group_y id_other prev_other group_other tail rule_correct same_line two_ends',sample)


COLUMNS='strata informative used correct opposite fraction mh observed expected p_high p_low positive negative tied sign_high'


def distribution():
    out=[]
    for ind in ['ZL','IT','both','same','ZL+']:
        m='ZL' if ind in ('both','same') else ind
        cases=list(events(m,'Q',0,'any' if m==ind else ind))
        for excl in ['no77','all','noM']:
            z=[t for t in cases if not ((excl=='no77' and t.pg in ('f77v','f77r')) or (excl=='noM' and t.quire=='M'))]
            for minimum in [4,1]:
                for cat in ['in','image','line','para','uncertain']:
                    a=[t for t in z if t.edge==cat and len(t.stem)>=minimum]
                    if not a:continue
                    c=Counter((t.x,t.y) for t in a)
                    for unit in ['page','bifolio','quire','book','language','onlyPage']:
                        g=blocks(a,lambda t: (t.stem if unit!='onlyPage' else '', t.pg if unit in ('page','onlyPage') else
                             '' if unit=='book' else META[t.pg][unit]))
                        res=list(stats(g))
                        if unit not in ('page','bifolio','onlyPage'):res[-4:]=['']*4
                        out.append((ind,excl,minimum,cat,unit,len(a),c[1,1],c[1,0]+c[1,1],c[0,1],c[0,0]+c[0,1],*res))
    table('q_breaks.tsv','mode exclusion minimum edge level n q_y n_y q_nony n_nony '+COLUMNS,out)


if __name__=='__main__':
    check()
    same_context()
    distribution()
