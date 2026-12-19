"""Test whether the 61 optimum 8 x 22 rectangles can respect the ed overlaps."""
from cores import pairs
from shared import *

def links(ends,n=3):
    ends=set(ends)
    by=defaultdict(list)
    for s in sorted(ends):
        for i in range(1,len(s)+1):
            if s[i:] in ends:
                by[s[:i]].append((s[i:],s))
    out=[]
    for x,ps in by.items():
        for group in combinations(ps,n):
            if len({u for p in group for u in p})==2*n:out.append((x,group))
    return out

def remaining(ss,groups):
    """Y is one endpoint. EY and EEDY must be two additional comparable ends."""
    for x,group in groups:
        used={s for pair in group for s in pair}
        for y in sorted(used):
            extra=tuple(sorted(s for s in ss if s not in used and (s.endswith(y) or y.endswith(s))))
            yield x,group,y,extra

def best(c):
    raw=pairs(c,True,15)
    for row in csv.DictReader((B/'witness.tsv').open(),delimiter='\t'):
        if (row['dictionary'],row['rows'],row['empty'])!=('LatinAll','8','1'):continue
        ps=tuple(row['starts'].split(','))
        scores=Counter(s for p in ps for s in raw[p])
        t=sorted(scores.values(),reverse=True)[21]
        high=sorted(s for s,n in scores.items() if n>t)
        frontier=sorted(s for s,n in scores.items() if n==t)
        tot=0
        for extra in combinations(frontier,22-len(high)):
            tot+=1
            es=sorted(high+list(extra))
            assert sum(p+s not in c for s in es for p in ps)==7
            assert len({p+s for s in es for p in ps})==8*22
            yield ps,es
        assert tot==int(row['multiplicity'])
def main():
    it=bank()
    orig=next(it)[1]
    obs=pairs(orig,False)
    rows='ch sh k lk ok qok ot qot'.split()
    es=set.intersection(*(obs[p] for p in rows))
    p=links(es)
    assert any(x=='ed' and set(ys)=={(s,'ed'+s) for s in ('ar','al','y')} for x,ys in p)
    assert any(x=='ed' and y=='y' and {'ey','eedy'}<=set(v) for x,g,y,v in remaining(es,p))
    print('open56',len(p),'possible sets of three pairs. ed/y witnessed.')
    c=next(c for name,c in it if name=='LatinAll')
    details=[];checks=[]
    for pp,ss in best(c):
        options=[links(ss,t) for t in (1,2,3)]
        options2=list(remaining(ss,options[-1]))
        for x,g,y,v in options2:
            checks.append([len(details)+1,x,','.join(a+'~'+b for a,b in g),y,len(v),','.join(v)])
        details.append([len(details)+1,','.join(pp),','.join(ss),*[len(v) for v in options],','.join(sorted({x for x,v in options[-1]})),max((len(v) for x,g,y,v in options2),default=0)])
    assert len(details)==61
    for j in range(3):print('at least',1+j,'pairs',sum(row[3+j]>0 for row in details),'of',len(details))
    print('two additional nested endings',sum(row[-1]>=2 for row in details),'of',len(details))
    write('compatible.tsv','id starts endings one_pair two_pairs three_pairs shared_insertions max_other_nested',details)
    write('endchecks.tsv','id x pairs y n_others others',checks)
if __name__=='__main__':main()
