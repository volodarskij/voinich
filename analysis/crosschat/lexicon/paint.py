from image_test import *
from PIL import Image
from scipy.ndimage import label,distance_transform_edt
blue,red=labels('blue'),labels('red')
records=[]
for i,item in enumerate(main):
    if max(blue[i],red[i])!=1:continue
    p=pages[i];f=fol(p)
    pic=np.asarray(Image.open(T/'pics'/(item['id']+'.jpg')).convert('RGB'),int)
    h,w,_=pic.shape;r,g,b=pic.transpose(2,0,1)
    col=((blue[i]==1)&(b>r+15)&(b>g+6))|((red[i]==1)&(r>g+40)&(r>b+32))
    col[h*2//3:]=False
    lab,_=label(col,np.ones((3,3)));col&=np.bincount(lab.ravel())[lab]>=25
    if not col.any():continue
    dist=distance_transform_edt(~col)
    valid={t.name for t in text[p]}
    by=defaultdict(list)
    for t in f['words']:
        if t[0].split('.w')[0] in valid:by[t[1]].append(t)
    for words in by.values():
        for j,t in enumerate(words):
            if t[3] not in ('dain','dal','daiin','dar','dam','dair') or not t[2]:continue
            a,c,u,v=t[2];x=round((a+u)*w/(2*f['width']));y=round((c+v)*h/(2*f['height']))
            if not (0<=x<w and 0<=y<h):continue
            records.append(dict(p=p,q=q[i],sheet=sheet[i],id=t[0],word=t[3],agree=int(t[3]==t[4]),x=x,y=y,third=int(3*y/h),edge=int(j==0 or j==len(words)-1),dist=round(dist[y,x],3),area=int(col.sum()),target=int(t[3] in ('dain','dal'))))
write(D/'paint.tsv',records)
def test(rows,strict):
    rng=np.random.default_rng(550)
    groups=defaultdict(list);stats=defaultdict(list);fake=defaultdict(list)
    for t in rows:groups[t['p'],(t['third'],t['edge']) if strict else 0].append(t)
    for (p,_),v in groups.items():
        d=np.array([t['dist'] for t in v]);sel=np.array([bool(t['target']) for t in v])
        k=sel.sum()
        if not 0<k<len(v):continue
        real=d[~sel].mean()-d[sel].mean()
        a=rng.permuted(np.broadcast_to(d,(9999,len(v))),axis=1)
        null=a[:,k:].mean(1)-a[:,:k].mean(1)
        stats[p].append(np.r_[real,null]);fake[p].append(np.sort(d)[k:].mean()-np.sort(d)[:k].mean())
    result=np.mean([np.mean(v,0) for v in stats.values()],0)
    synth=np.mean([np.mean(v) for v in fake.values()])
    print(strict,len(stats),sum(len(v)for v in stats.values()),round(result[0],2),np.round(np.quantile(result[1:],[.025,.975]),2),np.mean(result>=result[0]-1e-8),round(synth,2),(1+sum(result[1:]>=synth-1e-8))/10000)
print('pages',len(set(t['p']for t in records)),Counter(t['word'] for t in records))
for mode in ('all','agree','dain','dal'):
    print(mode)
    for s in [False,True]:test([t for t in records if mode=='all' or mode=='agree' and t['agree'] or mode in ('dain','dal') and (t['word']==mode or not t['target'])],s)
