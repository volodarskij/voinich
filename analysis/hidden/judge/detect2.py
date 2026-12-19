import json,re,numpy as np
from collections import Counter
x=np.load('observed.npz')
def feature(n):return x['W'][:,list(x['wn']).index(n),:]
def phrase(stream):
 if not 3<=stream[0]<=len(stream)-1:return ''
 try: txt=stream[1:1+stream[0]].decode()
 except UnicodeDecodeError:return ''
 if re.fullmatch(r'[А-ЯЁа-яё ,.?!"\-]+',txt) and len(txt)>3:return txt
 return ''
a=feature('initialodd').astype(int)
m0=[phrase(bytes(row)) for row in np.packbits(a,axis=1)]
ix=np.arange(len(a))
normal=ix>=320
direct=np.array(m0)!=''
def resid(keep):
 d=np.load('summary.npz')
 fn=d['fn'];Z=d['Z']
 for qq in [np.clip(Z,-5,5),np.minimum(abs(Z),5)]:
    T=qq[:416][keep]; N=qq[416:]
    v=np.sqrt(T.var(0)/len(T)+N.var(0)/len(N))
    t=(T.mean(0)-N.mean(0))/np.maximum(v,.003)
    ind=np.argsort(-abs(t))
    print(len(T),[(str(fn[j]),round(float(t[j]),2)) for j in ind[:12]])
if __name__=='__main__':
 print('direct',direct.sum(),np.flatnonzero(direct&normal))
 print(', '.join(v for v in m0 if v))
 for i,k in enumerate([direct,normal,~direct&~normal]):
    print('group',i)
    print(np.histogram(a.sum(1)[k],np.arange(0,301,10))[0])
    for n in ['wordcdf','wordrankcdf','firstcdf','firstcdfRank']:
        z=feature(n)[k,0]
        print(n,np.histogram(z,np.arange(0,1.001,.05))[0])
 resid(~direct&~normal)
 resid(~direct&~normal&(a.sum(1)<115))
 print('wcdf odd high')
 print(np.round(feature('wordcdf')[~direct&~normal&(a.sum(1)>120),:5][:10],4))
