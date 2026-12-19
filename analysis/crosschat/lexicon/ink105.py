from lex import *
from PIL import Image
for p,n,nums in [('f77r',45,[9,10]),('f105r',15,[2,3,4]),('f105v',17,[1,2])]:
    f=fol(p)
    im=Image.open(D.parents[1]/'stage38'/'cache'/(p+'.jpg'))
    assert im.size==(f['width'],f['height'])
    gs=[g for g in f['glyphs'] if f['words'][g[0]][0] in [f'{p}.{n}.w{k}' for k in nums]]
    print(p,[g[1] for g in gs])
    for j in [1,2]:
        a,b=gs[j][2],gs[j+1][2]
        x=(a[2]+b[0])//2
        y=max(a[3],b[3])-20
        patch=np.array(im.crop((x-55,y-24,x+55,y+20)).convert('L'))
        print(a,b,'box gap',b[0]-a[2], 'percentiles',np.percentile(patch,[5,50,90]))
        for th in [120,140,160,180]:
            blank=(patch<th).sum(0)<=1
            runs=[(m.start()-55,m.end()-55)for m in re.finditer('1+', ''.join(map(str,blank.astype(int)))) if m.start()<=60 and m.end()>=50]
            print(th,runs)
