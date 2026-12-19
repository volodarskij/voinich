"""Descriptive decomposition after observing large contributions from quires M and T."""
from evaluate import D,load,write,loss,NAMES,np

def run(ed):
    raw=load(ed)
    rows=[]
    for t,name in enumerate(NAMES):
        m=raw['task']==t
        y=raw['y'][m]-2*t
        p=raw['prior_SPAM_page'][m,2*t:2 if t==0 else 6].copy()
        p/=p.sum(1,keepdims=True)
        page=raw['page'][m]
        index=np.arange(len(page))
        start=np.maximum.accumulate(index*np.r_[True,np.diff(page)!=0])
        n=index-start
        big=np.isin(raw['q'][m],['M','T'])
        right=p.argmax(1)==y
        def prefix(v):
            return np.vstack([np.zeros((1,v.shape[1])),v.cumsum(0)])
        a=prefix(np.eye(p.shape[1])[y])
        e=prefix(p)
        for tag,i in [('full',start),('last16',np.maximum(start,index-16))]:
            pred=p*(4+a[:-1]-a[i])/(4+e[:-1]-e[i])
            pred/=pred.sum(1,keepdims=True)
            gain=loss(y,p)-loss(y,pred)
            net=(pred.argmax(1)==y).astype(int)-right
            for group,k in [('all',n>=0),('MT',big),('other',~big)]:
                for cut,r in [('all',n>=0),('0-15',n<16),('16-63',(n>=16)&(n<64)),('64+',n>=64)]:
                    z=k&r
                    if not z.any():continue
                    pages,ix,counts=np.unique(page[z],return_inverse=True,return_counts=True)
                    def avg(v):return round(float((np.bincount(ix,weights=v[z])/counts).mean()),7)
                    rows.append(dict(task=name,history=tag,group=group,earlier=cut,n=z.sum(),
                                     pages=len(pages),previous=right[z].sum(),net=net[z].sum(),
                                     delta_pp=round(100*net[z].mean(),5),gain=round(gain[z].mean(),7),
                                     equal_page_pp=round(100*avg(net),5),equal_page_gain=avg(gain)))
    write(D/ed/'length.tsv',rows)
if __name__=='__main__':
    for e in ['ZL','IT']:run(e)
