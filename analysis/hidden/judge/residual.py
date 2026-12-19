from reader import *
pages=read('../public/challenge.jsonl')+read('../public/negative.jsonl')
if not Path('resids.npz').exists():
    ids,bits,code,L=zip(*list(rows(pages)))
    np.savez('resids.npz',bits=[list(i) for i in bits],code=[list(i) for i in code],L=L)
r=np.load('resids.npz')
bits,code,L=[r[i] for i in ['bits','code','L']]
bits=bits.astype('uint8');code=code.astype('uint8')
m1=[phrase(bytes(row)) for row in bits]
m2=[phrase(bytes(row)) for row in code]
d1=np.array(m1)!='';d2=np.array(m2)!=''
test=np.arange(len(L))<320
sus=test&~d1&~d2&(L.sum(1)>0)
blank=test&~d1&~d2&~sus
if __name__=='__main__':
    print(d1.sum(),d2.sum(),set(m1)^set(m2))
    for k in [d1,d2,sus,blank,~test]:
        print('N',k.sum(), 'A',sum(pages[i]['lang']=='A' for i in np.flatnonzero(k)))
        print('LL quantiles',np.percentile(L[k].sum(1),[0,10,50,90,100]).round(1))
        print('LL means',L[k].reshape(-1,15,20).mean(0).sum(1).round(2))
    for k in np.flatnonzero(sus):
        print(k,round(L[k].sum(),1),bytes(bits[k]).hex()[:32])
