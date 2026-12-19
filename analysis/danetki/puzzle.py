"""Page as a puzzle. A decision from a pair of line silhouettes."""
from common import *
from itertools import groupby
from math import ceil

def chunks(d,phase=0):
    lines,g=index(d)
    for k,item in groupby(lines,key=lambda i:d['lines'][i][2]):
        if not k:continue
        indexes=list(item)
        for start in range(phase,len(indexes)-3,4):
            q=indexes[start:start+4]
            if q[-1]-q[0]==3:yield q

def lineprofiles(d):
    lines,gs=index(d); ws=d['words']; L=d['lines']
    P={}
    xx=np.arange(0,d['width'],5)
    for i,inds in lines.items():
        b=L[i][4]
        if not b or not b[4] or b[-1]:continue
        y=baseln(L[i],xx)
        h=b[4]
        mask=np.zeros(len(xx),bool); gaps=mask.copy()
        lower=np.zeros(len(xx)); upper=lower.copy()
        start=[];allg=[];prev=None;before=-1
        for j,k in enumerate(inds):
            gl=gs[k]
            if not gl:prev=None;continue
            for z,t in enumerate(gl):
                if not t[2] or t[3]!='T1':
                    prev=None;continue
                l,u,r,v=t[2]
                if not l<r or not u<v:prev=None;continue
                if prev is not None and 0<=l-prev<=3*h:
                    mask[ceil(prev/5):ceil(l/5)]=True
                    if before+1==j and z==0 and l-prev>=.4*h:
                        gaps[ceil(prev/5):ceil(l/5)]=True
                s=slice(ceil(l/5),ceil(r/5))
                mask[s]=True
                lower[s]=np.maximum(lower[s],(v-y[s])/h)
                upper[s]=np.maximum(upper[s],(y[s]-u)/h)
                prev=r;before=j
                if good(t[1]) and 0<j<len(inds)-1:
                    allg.append(((l+r)/2,t[1],t[2]))
                    if not z:start.append(((l+r)/2,t[1]))
        P[i]=(mask,np.clip(lower,0,2.5),np.clip(upper,0,4.5),gaps.astype(float),start,h,allg)
    return P

def pairs(P,q,jump):
    a,b,c,d=[P[j] for j in q]
    # Positive jump samples a lower line to the right of a fixed upper line.
    l=np.arange(max(0,-jump),min(len(a[0]),len(a[0])-jump))
    r=l+jump
    mask=a[0][l]&b[0][r]&c[0][l]&d[0][r]
    if mask.sum()<60:return
    bot=(a[1]-c[1])[l[mask]]
    top=(d[2]-b[2])[r[mask]]
    hit=float(np.mean((bot-bot.mean())*(top-top.mean())))
    return hit,mask.sum()

def first(left,right,h):
    if not left or not right:return
    a=Counter(w for x,w in left); b=Counter(w for x,w in right)
    ex=sum(a[k]*b[k] for k in a)/(len(left)*len(right))
    same=[s==t for x,s in left for y,t in right if abs(x-y)<=h]
    if same:return np.mean(same)-ex,len(same)

def run(phase=0,all_shifts=True):
    rows=[]
    for d in pages():
        P=lineprofiles(d)
        for q in chunks(d,phase):
            if not all(j in P for j in q):continue
            p=pairs(P,q,0)
            if p is None:continue
            a,b,c,e=[P[j] for j in q]
            mask=a[0]&b[0]&c[0]&e[0]
            m=float(np.mean(((a[3]-e[3])*(c[3]-b[3]))[mask]))
            h=np.mean([v[5] for v in (a,b,c,e)])
            firsts=[[(x,s) for x,s in v[4] if mask[min(len(mask)-1,round(x/5))]] for v in (a,b,c,e)]
            z=[first(firsts[i],firsts[j],h) for i,j in [(0,2),(1,3),(0,1),(2,3)]]
            slope=(z[0][0]+z[1][0]-z[2][0]-z[3][0])/2 if all(z) else None
            row=dict(p=d['folio'],q=d['quire'],sheet=d['bifolio'],start=d['lines'][q[0]][0],i=q[0],xcount=p[1],
                     R1=.5*np.sign(round(p[0],12)),C=p[0],R2=m,R3=slope,aligns=sum(t[1] for t in z) if all(z) else 0)
            if all_shifts:
                for j in [-20,-10,-6,-4,-2,-1,1,2,4,6,10,20]:
                    f=pairs(P,q,j)
                    row[str(j*5)]=.5*np.sign(round(f[0],12)) if f else None
            rows.append(row)
    return rows

def assess(rows,col,which='all'):
    usable=[r for r in rows if r[col] is not None and r[col]!='' and
            (which=='all' or (which=='other' and r['q'] not in 'MT') or r['q']==which)]
    by=Counter()
    for r in usable:by[r['sheet']]+=float(r[col])/len(usable)
    s=sign(col,by.values(),314805,num=99999,n=len(usable))
    return dict(**s,which=which,sheets=len(by),wins=sum(float(r[col])>0 for r in usable),
                ties=sum(float(r[col])==0 for r in usable))

if __name__=='__main__':
    rows=run()
    save(B/'puzzle_rows.tsv',rows)
    ans=[assess(rows,c,w) for w in ['all','other','M','T'] for c in ['R1','C','R2','R3']]
    shifts=[assess(rows,c) for c in list(rows[0])[11:]]
    save(B/'puzzle.tsv',ans);save(B/'puzzle_shift.tsv',shifts)
    for a in ans[:4]:print(a)
