"""Exploratory controls motivated by line and couplet divergence. Run after test_verse.py."""
import sys
sys.dont_write_bytecode=True
from test_verse import iv, model, diffval, np, defaultdict, write, bifolios

def readpars(rows):
    pars=[]
    for r in rows:
        if r.q!='M':continue
        if not pars or r.start or pars[-1][-1].end or (pars[-1][-1].kind,pars[-1][-1].p)!=(r.kind,r.p):
            pars.append([])
        pars[-1].append(r)
    return pars

def report(name,data,summary):
    # Descriptive page-resampling intervals, no additional tests.
    for title,values in data.items():
        bypage=defaultdict(list)
        bybif=defaultdict(list)
        for page,bif,v in values:
            bypage[page].append(v)
            bybif[bif].append(v)
        x=np.array([v for _,_,v in values])
        sums=np.array([sum(v) for v in bypage.values()])
        weights=np.array([len(v) for v in bypage.values()])
        draws=np.random.default_rng(1281).integers(len(sums),size=(20000,len(sums)))
        means=sums[draws].sum(1)/weights[draws].sum(1)
        lo,hi=np.percentile(means,[2.5,97.5])
        summary.append(dict(book=name,test=title,N=len(values),pages=len(sums),
            mean=x.mean(),lo=lo,hi=hi,**{f'b{k}':np.mean(bybif[k]) for k in range(1,6)}))

def evaluate(book,join,summary,detail,cuts):
    rows=[r for r in iv.read(book,join) if r.kind.startswith('P')]
    f,*_=model(rows)
    bif=bifolios(book)
    label=book+('_join' if join else '')
    data=defaultdict(list)
    def edge(r,t):
        return f(r.words[-1],t.words[0])
    def shifted(x,y,z,loc):
        # Cut three successive lines x,y,z at one internal full stop.
        # Subsequences x_tail+y_head and y_tail+z_head are synthetic lines.
        sides=[]
        for r in (x,y,z):
            n=len(r.words)
            if n<3:return None
            i={'+1':1,'-1':n-1,'middle':n//2}[loc]
            if r.cuts[i-1]!='.':return None
            sides.append((r.words[i-1],r.words[i]))
        (a,b),(c,d),(e,g)=sides
        return diffval(f(c,d),f(e,b))
    for par in readpars(rows):
        page=par[0].p
        def add(key,v):
            if v is not None:data[key].append((page,bif[page],v))
        for i in range(1,len(par)-2):
            a,b,c,d=par[i-1:i+3]
            true=edge(b,c)
            rev=edge(c,b)
            actual=diffval(true,rev)
            if actual is None:continue
            add('true',actual)
            if a.kind=='P0' and c.line==b.line+1:add('plain_no_skips',actual)
            if not any(set(x.cuts)&{'<->','<~>'} for x in (b,c)):add('no_gaps',actual)
            # Adjacent displaced cuts tested on the same set of actual joins.
            near1=shifted(a,b,c,'-1')
            near2=shifted(b,c,d,'+1')
            mid1=shifted(a,b,c,'middle')
            mid2=shifted(b,c,d,'middle')
            cuts.append(dict(book=label,left=b.name,right=c.name,actual=actual,
                             minus1=near1,plus1=near2,mid_l=mid1,mid_r=mid2))
            if near1 is not None and near2 is not None:
                if i>=2 and i+2<len(par)-1:
                    add('inner_adjacent_less_actual',(near1+near2)/2-actual)
                add('match_actual',actual)
                add('match_minus1',near1)
                add('match_plus1',near2)
                add('match_adjacent',(near1+near2)/2)
                add('adjacent_less_actual',(near1+near2)/2-actual)
            if mid1 is not None and mid2 is not None:
                if i>=2 and i+2<len(par)-1:
                    add('inner_middle_less_actual',(mid1+mid2)/2-actual)
                add('match_actual_mid',actual)
                add('match_middle',(mid1+mid2)/2)
                add('middle_less_actual',(mid1+mid2)/2-actual)
            if i<2 or i+2>=len(par)-1:continue
            fake=edge(d,a)
            forward3=edge(a,d)
            if fake is None or forward3 is None:continue
            delta=true-fake
            direction=((true-rev)+(forward3-fake))/2
            proximal=((true+rev)-(forward3+fake))/2
            assert np.isclose(direction+proximal,delta)
            phase='odd' if (i+1)%2 else 'even'
            for key,v in [('total',delta),('short',actual),('long',forward3-fake),
                          ('direction',direction),('proximity',proximal)]:
                add(phase+'_'+key,v)
                add('all_'+key,v)
            detail.append(dict(book=label,left=b.name,right=c.name,phase=phase,first=a.name,last=d.name,
                          sBC=true,sDA=fake,sCB=rev,sAD=forward3,delta=delta,
                          direction=direction,proximity=proximal))
    report(label,data,summary)
    print(label,flush=True)

if __name__=='__main__':
    summary=[]; detail=[]; cuts=[]
    for book,join in [('ZL',False),('IT',False),('ZL',True)]:
        evaluate(book,join,summary,detail,cuts)
        write('controls.tsv',summary)
        write('four_lines.tsv',detail)
        write('cut_profile.tsv',cuts)
