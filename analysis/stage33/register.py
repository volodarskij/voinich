from source import *
from PIL import Image
import numpy as np
from numpy.fft import rfft2,irfft2
S=B/'mirror'
names={x['file'].split('/')[1].split('.')[0]:tuple(map(int,x['url'].split('/')[-4].split(',')[:2])) for f in ('urls.tsv','other.tsv') for x in load(S/f) if x['file'].startswith('mirror/')}
@lru_cache(4)
def A(p):
    return np.asarray(Image.open(S/(p+'.jpg')).convert('L'),dtype=float)
def cc(X,Y):
    r,c=X.shape;h,w=Y.shape
    def box(I):
        I=np.pad(I,((1,0),(1,0))).cumsum(0).cumsum(1)
        return I[h:,w:]+I[:-h,:-w]-I[:-h,w:]-I[h:,:-w]
    total=box(X)
    var=np.maximum(1e-10,box(X**2)-total**2/Y.size)
    Y=Y-Y.mean()
    # Valid matches only. Wraparound excluded.
    return irfft2(rfft2(X)*rfft2(Y,s=X.shape,axes=(0,1)).conj(),s=X.shape,axes=(0,1))[:r-h+1,:c-w+1]/np.sqrt(var*np.sum(Y**2))
def corr(X,Y):
    return np.corrcoef(X.flatten(),Y.flatten())[1,0]
def locate(p,boxes,targets,dxy,half=480,emit=True):
    rows=[]
    for box in boxes:
        kind,a,b,c,d=box
        Y=A(p)[b:d,a:c]; h,w=Y.shape
        for t in targets:
            for flip in range(2):
                U=Y[:,::-1] if flip else Y
                X=A(t)
                rx,ry=dxy
                x0=max(0,rx-w//2-half);y0=max(0,ry-h//2-half)
                M=cc(X[y0:ry-w*0-h//2+h+half,x0:rx-w//2+w+half],U)
                j,i=np.unravel_index(M.argmax(),M.shape)
                x,y=x0+i,y0+j
                v=M[j,i]
                M[max(0,j-25):j+26,max(0,i-25):i+26]=-2
                u=M.max()
                V=X[y:y+h,x:x+w]
                assert abs(corr(V,U)-v)<1e-8
                top=corr(V[:h//2],U[:h//2]);low=corr(V[h//2:],U[h//2:])
                orig=(names[p][0]+a,names[p][1]+b)
                dst=(names[t][0]+x,names[t][1]+y)
                item=dict(src=p,part=kind,x=orig[0],y=orig[1],width=w,height=h,target=t,flip=flip,X=dst[0],Y=dst[1],dx=dst[0]-orig[0],dy=dst[1]-orig[1],peak=round(v,5),second=round(u,5),above=round(top,5),below=round(low,5))
                rows.append(item)
                if emit: print(p,kind,t,flip,*[item[k] for k in ('X','Y','dx','dy','peak','second','above','below')])
    return rows
if __name__=='__main__':
    rows=locate('f50r',[('two',589,551,650,676),('top',589,551,650,619),('low',603,641,644,681)],['f51r','f50v','f49v'],(620,610))
    rows+=locate('f50v',[('green',722,551,779,675),('edge',720,592,783,663),('spots',723,657,771,687)],['f49v','f51r','f50r'],(620,610))
    write(S/'hits.tsv',rows)
