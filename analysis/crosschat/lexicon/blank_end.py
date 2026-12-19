from lex import *
from PIL import Image
for p,n in [('f111r',35),('f112r',10),('f104r',9)]:
    f=fol(p)
    im=np.asarray(Image.open(D.parents[1]/'stage38/cache'/(p+'.jpg')).convert('L'))
    assert im.shape==(f['height'],f['width'])
    w=[w for w in f['words']if w[0].startswith(f'{p}.{n}.')][-1]
    widths=[z[2][2]-z[2][0] for z in f['words'] if z[2] and z[3]==z[4]=='daiin']
    x,y,u,v=w[2];print(w[0],w[3:5],u-x,'daiin',widths)
    for t in (110,130,150):
        strip=im[y:v,u+3:u+203]
        print(t,'dark',round(np.mean(strip<t),4),'ink in dam',round(np.mean(im[y:v,x:u]<t),4),'clear width',next((i for i,z in enumerate((strip<t).sum(0)) if z>=3),len(strip.T)))
