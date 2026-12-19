"""Transfer the frozen methods to local control glyphs, then compare same-hand models."""
from optical import *
from local_points import local

def analyze():
    if not cache.is_file():prepare()
    z=np.load(cache)
    rows=read('strokes.tsv')
    X=features(z['x']);y=np.array([1 if r['label']=='a' else -1 for r in rows])
    h=np.array([int(r['hand']) for r in rows])
    eligible=np.array([int(r['used']) for r in rows])>0
    use=(h!=4)&eligible
    same=(h==4)&eligible
    assert use.sum()==24694 and same.sum()==316
    path={r['image']:B/r['path'] for r in read('images.tsv')}
    im=np.asarray(Image.open(path['1006199']))
    lc=list(local())
    val=sample(im,*zip(*((x,y,s,a) for loc,l,x,y,a,s in lc)))
    val=np.concatenate([val,z['t'][::81]])
    labels=[(loc,l) for loc,l,*_ in lc]+[(a,'target') for a,*_ in centers()]
    L=np.array([{'a':1,'o':-1}.get(l,0) for _,l in labels]);mask=L!=0
    assert mask.sum()==23
    Y=features(val)
    vals={'ridge':train(X[use],y[use],.0001)(Y),
          'knn':nearest(X[use],y[use],Y),
          'notch':np.array([outline(v) for v in val]),
          'ridge4':train(X[same],y[same],.02)(Y),
          'knn4':nearest(X[same],y[same],Y,n=11)}
    out=[];summary_rows=[]
    for i,(loc,l) in enumerate(labels):
        out.append((loc,l,*('a' if v[i]>0 else 'o' if v[i]<0 else '=' for v in vals.values()),
                  *(v[i] for v in vals.values())))
    for model,s in vals.items():
        target=s[labels.index(('f69v.27','target'))]
        oo=(L==-1)&(s>target)
        summary_rows.append((model,*summary(L[mask],s[mask]),target,int(oo.sum()),
                             ','.join(labels[i][0] for i in np.flatnonzero(oo))))
    write('local_predictions.tsv','locus label '+' '.join(vals)+' '+' '.join(k+'_score' for k in vals),out)
    write('local_scores.tsv','model n a correct_a o correct_o BA disputed n_o_less_similar examples',summary_rows)
if __name__=='__main__':analyze()
