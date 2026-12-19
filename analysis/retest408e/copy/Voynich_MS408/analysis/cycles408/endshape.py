"""Estimate the two round signs in each of four passages, without text features."""
from optical import *
WORDS=['f116v.1.w1','f104r.28.w4','f79v.39.w4','f79v.39.w5','f76r.55.w3','f76r.55.w4']
sides={w.split('.')[0] for w in WORDS}
def frames():
    with zipfile.ZipFile(B.parent/'stage30/refs/explorer.zip') as f:
        for w in WORDS:
            pg=w.split('.')[0]
            d=json.loads(f.read('data/v1/folio/'+pg+'.json'))
            for j,(idx,ch,box,tier,*rest) in enumerate(d['glyphs']):
                if d['words'][idx][0]!=w or ch not in ('a','o'):continue
                assert box and tier=='T1' and d['glyphs'][j+1][1]=='r'
                x,y,u,v=box
                yield pg,w,j,int(d['hand']),(x+u)/2,(y+v)/2,(u-x+v-y)/2,0
def analyze():
    if not cache.is_file():prepare()
    z=np.load(cache)
    rows=read('strokes.tsv')
    X=features(z['x']);y=np.array([1 if r['label']=='a' else -1 for r in rows])
    h=np.array([int(r['hand']) for r in rows])
    use=np.array([r['used']=='1' and r['page'] not in sides for r in rows])
    char=np.array([r['next']=='r' and r['previous']=='-' for r in rows])
    path={pg:B/r['path'] for r in read('images.tsv') for pg in r['pages'].split()}
    f=list(frames())
    assert len(f)==8
    write('end_centers.tsv','page word glyph hand x y size angle',f)
    allpoints=[];pixels=[];prev=''
    for j,(pg,word,idx,hand,x0,y0,size,base) in enumerate(f):
        if pg!=prev:prev=pg;im=np.asarray(Image.open(path[pg]))
        pts=[]
        for dx,dy,k,da in product([0,-.08,.08],[0,-.08,.08],[1,.9,1.1],[0,-6,6]):
            pts.append((j,dx,dy,k,da,x0+dx*size,y0+dy*size,k*size,da))
        allpoints+=pts
        pixels.append(sample(im,*zip(*(x[-4:] for x in pts))))
    Y=np.concatenate(pixels)
    fy=features(Y)
    notch_y=np.array([outline(v) for v in Y])
    perf=[];checks=[];pred=[];disturb=[]
    for hold in (3,2,0):
        training=(h!=hold)&use
        test=(h==hold)&use&char if hold else np.zeros(len(rows),bool)
        col=np.concatenate([X[test],fy])
        values=dict(ridge=train(X[training],y[training],.0001)(col),
                    knn=nearest(X[training],y[training],col),
                    notch=np.concatenate([np.array([outline(v) for v in z['x'][test]]),notch_y]))
        loc=np.flatnonzero(test)
        for key,v in values.items():
            n=len(loc)
            if n:perf.append((hold,training.sum(),key,*summary(y[test],v[:n])))
            for j,(pg,w,idx,hand,*coord) in enumerate(f):
                if hold and hand!=hold:continue
                s=v[n+j*81:n+(j+1)*81]
                pred.append((hold,j,pg,w,idx,key,'a' if s[0]>0 else 'o',int((s>0).sum()),int((s<0).sum()),s[0],np.median(s),s.min(),s.max()))
        for i,k in enumerate(loc):
            checks.append((hold,k,rows[k]['word'],rows[k]['label'],*(v[i] for v in values.values())))
        for j,q in enumerate(allpoints):
            if hold and f[q[0]][3]!=hold:continue
            disturb.append((hold,*q,*(v[len(loc)+j] for v in values.values())))
    write('end_scores.tsv','excluded train model n a correct_a o correct_o BA',perf)
    write('end_checks.tsv','excluded index word expected ridge knn notch',checks)
    write('end_predictions.tsv','excluded j page word id model center n_a n_o score median min max',pred)
    write('end_disturb.tsv','excluded j dx dy k delta x y size angle ridge knn notch',disturb)
if __name__=='__main__':analyze()
