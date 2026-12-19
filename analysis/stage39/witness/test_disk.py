"""f67v1 sectors and f67r2 zones. Run with python3 -B test_disk.py; no network."""
from pathlib import Path
import sys,re
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from source import read,write,url
from geometry import OFF,stars,axes,group,visual,np
from itertools import product, permutations
books={book:{r.name:r for r in read(book)} for book in ('ZL','IT')}
def positions(n):return f'f67v1.{n}'
def variants(s):
    """Expand only explicit IVTFF alternatives, preserve '?'."""
    m=re.search(r'\[([^][]*)\]',s)
    if not m:yield s;return
    for v in m[1].split(':'):yield from variants(s[:m.start()]+v+s[m.end():])
def sizes(raw):
    s=re.sub('<[^>]*>','',raw)
    return {(max([len(m[0]) for m in re.finditer(r'i+',v)]+[0]),
             max([len(m[0]) for m in re.finditer(r'i+(?:[nrlm](?=$|[.,]))?',v)]+[0])) for  v in variants(s)}
def rank(x):
    """Midranks, ties allowed."""
    return ((x[:,None]>x).sum(axis=1)+(x[:,None]==x).sum(axis=1)*0.5+0.5)
def rho(x,y):return np.corrcoef(rank(x),rank(y))[0,1]
def vec(x):return ' '.join(map(str,x))
def region(box):return url('f67v1',','.join(map(str,box)))
def view(a):
    low=np.min(a,axis=0)-105
    return region([*low,*((np.max(a,axis=0)-low)+105)])
def stats():
    which,sep=group()
    count=np.bincount(which)
    assert count.tolist()==visual
    order=[*range(16,30),13,14,15]
    N=len(count)
    # Geometric table in original scan pixels. Adjacent axes: earlier, later clockwise.
    table=[]
    for j in range(N):
        pts=stars[which==j]+OFF
        edges=axes[[j,(j+1)%N]].reshape(-1,2)+OFF
        a,b=order[j],order[(j+1)%N]
        obs=dict(sector=j+1,stars=count[j],centres=' '.join(f'{x},{y}' for x,y in pts),min_px=round(min(sep[which==j]),1),
                 prev=positions(a),next=positions(b),axis_prev=' '.join(f'{x},{y}' for x,y in edges[:2]),
                 axis_next=' '.join(f'{x},{y}' for x,y in edges[2:]),url=view(np.vstack([pts,edges])))
        for book,text in books.items():
            for n,tag in [(a,'prev'),(b,'next')]:
                s=text[positions(n)].raw
                # ZL has two explicitly bracketed radial readings. Both alternatives agree about i.
                measures=sizes(s)
                assert len(measures)==1
                u,v=next(iter(measures))
                obs.update({f'{book}_{tag}':s,f'{book}_{tag}_i':u,f'{book}_{tag}_i_end':v})
        table.append(obs)
    write(D/'sectors.tsv',table)
    all_scores=[]
    for book,edge,method in product(books,['prev','next'],['i','i_end']):
        x=np.array([row[f'{book}_{edge}_{method}'] for row in table])
        avail=x>0
        # Rotate all method vectors by the same shift to preserve dependence between tests.
        pair=[(np.sum(x==np.roll(count,k)),rho(x,np.roll(count,k))) for k in range(N)]
        print(book,edge,method,vec(x),int(avail.sum()),pair[0],sum((x==count)&avail))
        all_scores.append((book,edge,method,x,pair))
    scores=np.array([p[-1] for p in all_scores])
    # Exploratory conditional test. Shuffle the six entire i-bearing lines across
    # their own slots. Both transcriptions and both edges move together.
    active=np.array([i for i,row in enumerate(table) if row['ZL_prev_i']>0])
    assert len(active)==6
    conditional=[]
    for b,e,m,x,pair in all_scores:
        pos=active-(e=='next')
        assert len(pos)==(x>0).sum() and (x[pos]>0).all()
        conditional.append([sum(x[list(p)]==count[pos]) for p in permutations(pos)])
    conditional=np.array(conditional)
    out=[]
    for j,(book,edge,method,x,pair) in enumerate(all_scores):
        row=dict(book=book,edge=edge,method=method,series=vec(x),nonzero=sum(x>0),n=N)
        for k,key in enumerate(['match','rho']):
            t=scores[j,0,k]
            means=scores[j,:,k].mean()
            row[key]=round(t,5)
            row[key+'_null_mean']=round(means,5)
            row[key+'_p']=round(float((scores[j,:,k]>=t-1e-10).mean()),5)
            # Single-step maximum for the four combinations within one transcription.
            row[key+'_p_max']=round(float((scores[j//4*4:j//4*4+4,:,k].max(0)>=t-1e-10).mean()),5)
            row[key+'_p_both']=round(float((scores[:,:,k].max(0)>=t-1e-10).mean()),5)
        row['match']=int(row['match'])
        row['conditional_p']=round(float((conditional[j]>=row['match']).mean()),5)
        row['conditional_p_both']=round(float((conditional.max(0)>=row['match']).mean()),5)
        out.append(row)
    write(D/'test.tsv',out)
    write(D/'rotations.tsv',[dict(book=b,edge=e,method=m,shift=k,match=n,rho=round(r,5)) for b,e,m,x,pairs in all_scores for k,(n,r) in enumerate(pairs)])
    # Sensitivity: each of the 4 conflicting i lengths may follow either transcription.
    # Includes '?' IT on a seventh (otherwise i-free) line via ZL, never invents a new i.
    bounds=[]
    for edge,i in product(['prev','next'],[0,1]):
        method=['i','i_end'][i]
        choices=[]
        for r in table:
            vals={r[f'{b}_{edge}_{method}'] for b in books if '?' not in r[f'{b}_{edge}']}
            choices.append(sorted(vals))
        vals=np.array([(np.sum(x==count),rho(np.array(x),count)) for x in product(*choices)])
        bounds.append(dict(edge=edge,method=method,combinations=len(vals),matches_min=int(vals[:,0].min()),matches_max=int(vals[:,0].max()),rho_min=round(vals[:,1].min(),4),rho_max=round(vals[:,1].max(),4)))
    write(D/'bounds.tsv',bounds)
if __name__=='__main__':stats()
