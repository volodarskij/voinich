"""Fixed numerical samples at all the planned positions. Keep the pixels in a local cache."""
from zoom import *
from optical import np,Image,sample,features,train,nearest,product,cache,prepare
def windows():
    for what in ('manual','first'):
        for i,(pic,x,y,a,d),q in points(what):
            cs=cos(radians(a));sn=sin(radians(a))
            z=([0,-.08,.08],[0,-.08,.08],[1,.9,1.1],[0,-6,6])
            if what=='first':z=([0],[0],[1],[0])
            for j,(sx,sy,k,turn) in enumerate(product(*z)):
                yield [i,what,j,pic,sx,sy,k,turn,x+(sx*cs+sy*sn)*d,y+(sy*cs-sx*sn)*d,d*k,a+turn]
def run():
    rows=list(windows())
    tbl('oval_frames','n series j file dx dy scale da x y size theta',rows)
    if not cache.is_file():prepare()
    photos={int(r['image'])-1006000:B/r['path'] for r in read('images.tsv')}
    pix=np.zeros((len(rows),28,28),dtype='uint8')
    for pic in sorted(set(r[3] for r in rows)):
        indices=[i for i,r in enumerate(rows) if r[3]==pic]
        im=np.asarray(Image.open(photos[pic]))
        pix[indices]=sample(im,*zip(*(rows[i][-4:] for i in indices)))
        del im
    np.savez(T/'private.npz',samples=pix)
    tr=read('strokes.tsv')
    trainmask=np.array([r['used']=='1' and r['hand']!='4' for r in tr])
    X=features(np.load(cache)['x'][trainmask]);y=np.array([1 if r['label']=='a' else -1 for r in tr])[trainmask]
    Y=features(pix)
    print('training',len(y),int((y>0).sum()),'windows',len(rows))
    table=zip(train(X,y,.0001)(Y),nearest(X,y,Y))
    tbl('oval_simple','linear near',table)
if __name__=='__main__':run()
