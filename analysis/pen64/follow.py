"""Exploratory: identify an interpretable boundary after the model score."""
from experiment import *
from itertools import product
from math import comb
from functools import reduce

Record=namedtuple('Record','q p row j size w right x y core tail lag')
def records(rows,lag=1):
    for r in rows:
        a=r.words
        for j in range(1,len(a)-lag):
            w=a[j];b=a[j+lag]
            if not (w.startswith(('ch','sh')) and b):continue
            if r.cuts[j-1:j+lag]!=['.']*(lag+1) or not all(a[j-1:j+lag+1]):continue
            # As before, skip the immediately repeated residual on either side.
            if any((v:=variant(z,'P')) and v[0]==variant(w,'P')[0] for z in [a[j-1],a[j+1]]):continue
            yield Record(r.q,r.p,r.name,j+1,len(a),w,b,int(w.startswith('sh')),int(b.startswith('q')),
                         w[2:],b.removeprefix('q'),lag)

def exactnull(n,h,k):
    lo=max(0,k+h-n); hi=min(k,h)
    return np.array([0.]*lo+[comb(h,a)*comb(n-h,k-a)/comb(n,k) for a in range(lo,hi+1)])
def run(book,events,scope,rest,edge,lag):
    groups=defaultdict(list)
    for r in events:
        if rest!='any' and not r.tail.startswith('o'):continue
        if edge=='middle' and r.j+lag>=r.size:continue
        if edge=='deep' and (r.j<=2 or r.j+lag>=r.size-1):continue
        if edge=='strict' and (r.j+lag>=r.size or r.j==2):continue
        if scope=='zone':loc=(r.p,min(2,(r.j-1)*3//r.size))
        elif scope=='base':loc=(r.p,r.right.startswith(('qok','ok')),len(r.tail))
        else:loc=getattr(r,scope)
        groups[loc,r.core,r.tail if rest=='both' else ''].append(r)
    dist=np.array([1.]);hits=tot=ncells=pairs=rev=0
    qdif=Counter();facenum=set()
    qrate0=qrate1=den=0.
    for key,rs in groups.items():
        n=len(rs); h=sum(r.x for r in rs);k=sum(r.y for r in rs); hk=sum(r.x*r.y for r in rs)
        if not (0<h<n):continue
        # Same weights as in the paired test. Marginal q rates include the tied strata.
        wt=h*(n-h)/n
        den+=wt;qrate1+=wt*hk/h;qrate0+=wt*(k-hk)/(n-h)
        if not (0<k<n):continue
        tot+=n;ncells+=1;hits+=hk
        pairs+=hk*(n-h-k+hk);rev+=(h-hk)*(k-hk)
        dist=np.convolve(dist,exactnull(n,h,k))
        qdif[rs[0].q]+=hk-h*k/n
        facenum.update(r.p for r in rs)
        if scope=='p' and rest=='both' and edge=='all' and lag==1:
            for a,b in product([i for i in rs if i.x],[i for i in rs if not i.x]):
                if a.y==b.y:continue
                both.append(dict(book=book,q=a.q,page=a.p,plus=a.y,where1=a.row+':'+str(a.j),words1=a.w+' '+a.right,
                                 where0=b.row+':'+str(b.j),words0=b.w+' '+b.right))
    if not ncells:return
    qd=[round(z,9) for z in qdif.values() if abs(z)>1e-10]
    pos=sum(z>0 for z in qd);neg=len(qd)-pos
    exactp=sum(comb(len(qd),x) for x in range(pos,len(qd)+1))/2**len(qd)
    results.append(dict(book=book,lag=lag,scope=scope,match=rest,edge=edge,
         groups=ncells,n=tot,pages=len(facenum),plus=pairs,minus=rev,
         given_ch=round(qrate0/den,5),given_sh=round(qrate1/den,5),delta=round((qrate1-qrate0)/den,5),
         obs=hits,expected=round(dist@np.arange(len(dist)),3),p=f'{dist[hits:].sum():.5g}',qplus=pos,qminus=neg,signp=round(exactp,5)))
    if edge=='all' and rest in ('both','o') and scope=='p' and lag==1:
        for q,z in sorted(qdif.items()):
            byq.append(dict(book=book,match=rest,q=q,observed_minus_expected=round(z,4)))

results=[];both=[];byq=[]
def main():
    loc=[]
    for book in ['ZL','IT']:
        rows=[r for r in iv.read(book) if r.kind.startswith('P')]
        for lag in (1,2):
            events=list(records(rows,lag));loc.extend(dict(book=book,**e._asdict()) for e in events)
            for s,t in [('p','both'),('q','both'),('p','any'),('p','o'),('row','o'),('zone','o'),('base','o')]:
                for edge in (['all','middle','deep'] if lag==1 else ['all']):run(book,events,s,t,edge,lag)
    save('boundary.tsv',results);save('examples.tsv',both);save('byq.tsv',byq);save('words.tsv',loc)
if __name__=='__main__':main()
