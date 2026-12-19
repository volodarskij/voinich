"""Study double maxima versus an exchangeable placement of dark labels.
No test of a historical person, no preselection of f82v.5 is assumed.
"""
from dark import *
def dataset():
    regular=read(OUT/'glyphs.tsv')
    pos={r['line']:r for r in read(OUT/'locations.tsv')}
    named={r['index']:r for r in read(OUT/'dark_samples.tsv') if r['g']=='k'}
    scores=defaultdict(dict);sheets=Counter()
    for r in read(OUT/'rank_normal.tsv'):
        if r['g']!='k':continue
        scores[r['index']][r['origin']]=float(r['rank'])
        if r['origin']=='F1':sheets[r['testblock'],r['hand']]+=1
    result=[]
    for s,sc in scores.items():
        if len(sc)<2:continue
        r=regular[int(s)];location=pos[r['line']]
        x,y,X,Y=ibox(r['box']);xh=float(location['xh'] or '0')
        h=(Y-y)/xh if xh>0 else 0
        n=sheets[r['sheet'],r['hand']]
        result.append(dict(word=r['word'],j=r['j'],p=r['p'],sheet=r['sheet'],h=r['hand'],N=n,pos=location['position'],pre=r['pre'],post=r['post'],ratio=round(h,4),
            r1=round(sc['F1']*n),r2=round(sc['H1']*n),F=sc['F1'],H=sc['H1'],maximum=int(round(max(sc.values())*n)==1),top01=int(max(sc.values())<=.01),
            dark=float(named[s]['fraction']) if s in named else '',invalid=int(r['word']=='f111r.41.w5')))
    return result
def stratify(r,kind):
    groups=[r['p']]
    if kind in ('position','height','literal'):groups.append(r['pos'])
    if kind in ('height','literal'):groups.append(int(r['ratio']*2))
    if kind=='literal':groups.append((r['pre'],r['post']))
    return tuple(groups)
def examine(rs,kind):
    by=defaultdict(list)
    for r in rs:
        if r['dark']!='':by[stratify(r,kind)].append(r)
    effect=defaultdict(lambda:np.zeros(4))
    for which in ('maximum','top01'):
        for cleaned in (False,True):
            rng=np.random.default_rng(1483);R=50000
            sim=np.zeros(R);obs=exp=N=movable=0
            for key,vals in sorted(by.items()):
                d=np.array([v['dark']for v in vals],float)
                ix=np.array([i for i,v in enumerate(vals) if v[which] and not (cleaned and v['invalid'])])
                if len(ix):
                    obs+=d[ix].sum();exp+=d.mean()*len(ix);N+=len(ix);movable+=len(ix)*(d.min()!=d.max())
                    # A uniform draw without replacement of len(ix) positions.
                    if d.min()==d.max():sim+=len(ix)*d[0]
                    else:
                        pick=np.empty((len(ix),R),np.int32)
                        for j in range(len(ix)):
                            pick[j]=rng.integers(len(d),size=R)
                            if j:
                                mask=(pick[:j]==pick[j]).any(axis=0)
                                while mask.any():
                                    pick[j,mask]=rng.integers(len(d),size=mask.sum())
                                    mask=(pick[:j]==pick[j]).any(axis=0)
                        sim+=d[pick].sum(axis=0)
                if which=='maximum' and cleaned and d.sum()>1e-6 and (1-d).sum()>1e-6:
                    v=np.array([[a['F'],a['H']]for a in vals])
                    # Pair dark with the same total non-dark weight in each stratum.
                    diff=((1-d)@v)*(d.sum()/(1-d).sum())-d@v
                    effect[vals[0]['sheet']]+=np.array([*diff,d.sum(),len(d)])
            yield dict(mode=kind,test=which,corrected=int(cleaned),eligible=sum(r['dark']!='' for r in rs),events=N,switchable=movable,observed=round(obs,5),expected=round(exp,5),q95=round(float(np.quantile(sim,.95)),5),p_ge=round(float(((sim>=obs-1e-5).sum()+1)/(R+1)),5))
    if effect:
        for i,k in enumerate(['F1','H1']):
            M=[v[i]/v[2] for v in effect.values()]
            avg,low,hi,p=permtest(M)
            yield dict(mode=kind,origin=k,blocks=len(M),dark=round(sum(v[2] for v in effect.values()),5),sample=int(sum(v[3]for v in effect.values())),shift=avg,low=low,high=hi,raw_p=p)
def run():
    data=dataset();rare=[r for r in data if r['maximum'] or r['top01']]
    write(OUT/'extreme_items.tsv',rare)
    result=[row for mode in ('page','position','height','literal') for row in examine(data,mode)]
    write(OUT/'extreme_null.tsv',[r for r in result if 'test' in r])
    write(OUT/'extreme_shift.tsv',[r for r in result if 'test' not in r])
    write(OUT/'extreme_scope.tsv',[dict(minimum_n=k,n=sum(r['N']>=k for r in data),groups=len({(r['sheet'],r['h'])for r in data if r['N']>=k}),
                 maxima=sum(r['maximum']for r in data if r['N']>=k),paired01=sum(r['top01']for r in data if r['N']>=k))for k in (1,10,100)])
if __name__=='__main__':run()
