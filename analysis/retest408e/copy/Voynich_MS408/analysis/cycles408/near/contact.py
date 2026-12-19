"""Space for frames after accounting for the lateral fold."""
from space import *
def main():
    ranks=[];moves=[];actual=[];obstacles=[]
    for category,predicate in [
       ('main',lambda z:z['point']=='outer' and z['width']=='median' and z['edge'].startswith('line') and z['radial']=='0' and z['offset']=='0'),
       ('variable',lambda z:z['width']!='point'),('center',lambda z:z['width']=='point')]:
        u=[q for q in rr('freedom') if predicate(q)]
        a=[float(q['present_min']) for q in u]
        b=[float(q['absent_max']) for q in u]
        ranks.append([category,len(u),sum(t>s for t,s in zip(a,b)),sum(s<0<t for s,t in zip(b,a)),min(a),max(b),min(np.array(a)-b)])
    outer=next(shapes())
    d,geo=outer
    _,l,r=next(profiles())
    frames=endpoints(geo)
    def margins(tt,d):
        x,y=polar(tt,d,geo)
        return np.minimum(x-l(y),r(y)-x)
    for i,z in enumerate(frames):
        t=z[6]+np.linspace(-.5,.5,301)*z[7]
        ma=margins(t,d)
        actual.append([i+1,z[6],z[7]/2,np.min(ma),np.mean(ma)])
    # Free placement in an otherwise vacant arc, moving a box up to 10 degrees.
    for u in rr('exposure'):
        i=int(u['line'])
        a=float(u['angle'])
        if u['present']=='1':continue
        for width in ('median','shortest','word'):
            w=dict(median=np.median(frames[:,7])*.5,shortest=min(frames[:,7])*.5,word=5.)[width]
            shifts=np.linspace(-10,10,101)
            t=a+shifts
            ma=margins(t[:,None]+np.linspace(-w,w,81),d).min(1)
            dist=(abs(wrap(t[:,None]-frames[None,:,6]))-frames[None,:,7]/2-w).min(1)
            ok=(ma>0)&(dist>0)
            ind=np.argmin(np.where(ok,abs(shifts),999))
            moves.append([i,width,w,ma[50],dist[50],int(any(ok)),shifts[ind] if any(ok) else '',ma[ind] if any(ok) else ''])
    tbl('space_ranks','category n ordered exact minimum_actual maximum_unframed difference',ranks)
    tbl('clearance','position theta half min mean',actual)
    tbl('flexible','line width half fixed neighbors possible shift clear',moves)
    print(ranks)
    print([(a[0],a[1],a[5],a[6]) for a in moves if a[5]])
if __name__=='__main__':main()

