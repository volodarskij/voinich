from lex import *
from PIL import Image
f=fol('f96v')
a=np.asarray(Image.open(D.parents[1]/'stage38/cache/f96v.jpg').convert('L'))
assert a.shape==(f['height'],f['width'])
for threshold in [120,140]:
    by=defaultdict(list);test=None
    for g,h in zip(f['glyphs'],f['glyphs'][1:]):
        w,v=[f['words'][t[0]] for t in (g,h)]
        if w[1]!=v[1] or not g[2] or not h[2]:continue
        x=(g[2][2]+h[2][0])//2;y=max(g[2][3],h[2][3])-20
        blank=(a[y-24:y+20,x-55:x+55]<threshold).sum(0)<=1
        size=max([0]+[len(m[0]) for m in re.finditer('1+', ''.join(map(str,blank.astype(int)))) if m.start()<=60 and m.end()>=50])
        if w[0]=='f96v.8.w3' and g[1]=='n' and h[1]=='s':test=size
        if w[3]==w[4] and v[3]==v[4]:by['inside' if w[0]==v[0] else 'space'].append(size)
    print(threshold,test,[(k,len(z),np.percentile(z,[10,50,90]).tolist(),sum(t<=test for t in z)) for k,z in by.items()])
