"""Shared baselines and horizontal alignment with gaps above."""
from common import *
from math import cos,pi

def phases(r,v,M):
    A=index(r)[0]; C=index(v)[0]
    P=np.linalg.inv(M[:2])
    # Locate a recto point in native verso coordinates, then find two
    # immediately flanking baselines with text at that horizontal position.
    items=[]
    for i,inds in C.items():
        line=v['lines'][i]
        if not line[4] or line[4][-1]:continue
        ranges=[]
        for u in inds:
            box=v['words'][u][8]
            if box:ranges.append((box[0],box[2]))
        items.append((line,ranges))
    fracs=[]
    for i,inds in A.items():
        line=r['lines'][i]
        for u in inds:
            box=r['words'][u][8]
            if not box:continue
            x=point(box)[0]; y=baseln(line,x)
            if y is None:continue
            X,Y=([x,y]-M[2])@P; X=v['width']-X
            at=sorted(baseln(l,X) for l,sl in items if any(a<=X<=b for a,b in sl))
            for a,b in zip(at,at[1:]):
                if a<=Y<b and 40<=b-a<=150:
                    fracs.append((Y-a)/(b-a))
    return np.array(fracs)

def ruling():
    rows=[]; bysheet=Counter()
    for n,r,v,M in maps():
        vals=phases(r,v,M)
        if len(vals)<10:continue
        co=float(np.cos(2*pi*vals).mean()); s=r['bifolio']
        rows.append(dict(leaf=n,sheet=s,n=len(vals),cos=co,sin=np.sin(2*pi*vals).mean(),
                         top=int((np.cos(2*pi*vals)>0).sum())))
        bysheet[s]+=co
    save(B/'S4_phase.tsv',rows)
    return sign('S4',np.array(list(bysheet.values()))/len(rows),456632,n=len(rows),twosided=True,threshold=.1)

def overlap(d):
    lines,glyphs=index(d); W=d['words']; L=d['lines']
    def template(i):
        if not L[i][4] or not L[i][4][4]:return []
        h=L[i][4][4]
        boxes=[W[u][8] for u in lines[i]]
        intervals=[(b[0],b[2],0) for b in boxes if b]
        for a,b in zip(boxes,boxes[1:]):
            if a and b and .4*h<=b[0]-a[2]<=3*h:intervals.append((a[2],b[0],1))
        return intervals
    T={i:template(i) for i in lines}
    for i,inds in lines.items():
        if not L[i][2] or not L[i][4]:continue
        for above in [True,False]:
            n=i-1 if above else i+1
            if n not in T or not T[n] or L[i][2]!=L[n][2]:continue
            for u in inds[1:-1]:
                for j,g in enumerate(glyphs[u]):
                    if g[3]!='T1' or not g[2] or not good(g[1]):continue
                    mid=point(g[2])[0]
                    for add in [-2,0,2]:
                        x=mid+add*L[n][4][4]
                        Y=next((c for a,b,c in T[n] if a<=x<b),None)
                        if Y is not None:
                            yield above,add,i,role(j,len(glyphs[u])),int(Y),tall(g[1]),g[1],g[2][2]-g[2][0],L[n][4][4]

def gaps():
    pools=defaultdict(lambda:defaultdict(lambda:([],[])))
    for d in pages():
        p=d['folio']
        for above,add,i,rl,Y,t,g,width,h in overlap(d):
            h1,m=pools[above,add,0][p,i,rl]
            h1.append(Y);m.append(t)
            if add==0:
                h1,m=pools[above,add,1][p,i,rl,int(width*2/h)]
                h1.append(Y);m.append(t)
    reports=[]
    for (above,add,w),pool in pools.items():
        res,places,marks=high_test('S5',pool.values(),562621)
        reports.append(dict(above=int(above),shift=add,width=w,gaps=places,marks=marks,**res))
    save(B/'S5_checks.tsv',reports)
    return next({k:v for k,v in row.items() if k not in ('above','shift','width','gaps','marks')} for row in reports if row['above'] and row['shift']==row['width']==0)

if __name__=='__main__':
    out=[ruling(),gaps()];save(B/'ruling.tsv',out);print(out)
