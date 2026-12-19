from register import *
from PIL import ImageFilter
def green(p,k):
    M=np.array(Image.open(S/(p+'.jpg')).filter(ImageFilter.GaussianBlur(k)),dtype=float)
    return M[:,:,1]-M[:,:,0]
def trial(p,v,boxes,letter):
    for k in [3,7,10]:
        F=green(p,k)[:,::-1]; Q=green(v,k)
        for a,b,w,h in boxes:
            m=cc(Q,F[b:b+h,a:a+w])
            j,i=map(int,np.unravel_index(m.argmax(),m.shape))
            peak=m[j,i]; m[max(0,j-40):j+41,max(0,i-40):i+41]=-10
            X=names[v][0]+F.shape[1]-1-letter[0]+i-a;Y=names[v][1]+letter[1]+j-b
            print(p,k,a,b,'d',i-a,j-b,'projection',X,Y,'peak %.3f other %.3f'%(peak,m.max()))
if __name__=='__main__':
    trial('f28v','f28r',[(220,90,800,400),(240,230,680,600),(280,50,680,1000)],(620,610))
    trial('f4r','f4v',[(420,5,320,160),(360,20,460,220),(370,0,500,165)],(620,610))
    # Exploration after seeing the unstable whole-plant match. Cap high
    # positive green where the painted foreground obscures the other side.
    for k in [3,7]:
        F=green('f28v',k)[:,::-1]; Q=green('f28r',k)
        for val in [0,-5,-10]:
            for a,b,w,h in [(220,90,800,400),(240,230,680,600),(280,50,680,1000),(170,150,700,780)]:
                m=cc(np.minimum(val,Q),F[b:b+h,a:a+w])
                j,i=map(int,np.unravel_index(m.argmax(),m.shape))
                print('cap',k,val,a,b,'d',i-a,j-b,'projection',686+i-a,1640+j-b,'%.3f'%m[j,i])
