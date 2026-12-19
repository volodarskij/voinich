from pathlib import Path
import numpy as np,csv,hashlib,zipfile,json,os
from collections import defaultdict,Counter
from PIL import Image
D=Path(__file__).resolve().parent
def read(n):
    with (D/n).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def save(n,h,r):
    with (D/(n+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t');out.writerow(h.split());out.writerows(r)
fields='heads blue red sides root'.split()
colors='red green blue dark'.split()
def main():
    prof={(r['book'],r['page']):r for r in read('../atlas/profiles.tsv')}
    labels={}
    for group,raters in [('list',['observer','second']),('key',['outside'])]:
        t='../stage38/theme/'
        maps=[{r['id']:r for r in read(t+a+'/labels.tsv')} for a in raters]
        for r in read(t+group+'.tsv'):
            ls=[m[r['id']] for m in maps]
            labels[r['p']]=[len(ls),*[ls[0][k] if all(l[k]==ls[0][k] for l in ls) else '?' for k in fields],ls[0]['note']]
    stars=defaultdict(list)
    for r in read('../stage29/images/manual.tsv'):
        i=int(r['scan'])-1006268
        stars['f'+str(112+i//2)+'rv'[i%2]].append([int(r['row']),int(r['nearest']),int(r['fill'])])
    z=zipfile.ZipFile(D.parent/'stage30/refs/explorer.zip')
    regions=[];pages=[];grid=[];links=[];view={}
    for book,p in prof:
        if book!='ZL':continue
        f=json.loads(z.read('data/v1/folio/'+p+'.json'))
        path=next(x for x in [D.parent/s/(p+'.jpg') for s in ['stage38/cache','stage34/hand/cache','stage35/trace/scans']]+[D/(f['service'][-2:]+'.jpg')] if x.exists())
        with Image.open(path) as im:
            W,H=im.size
            assert (W,H)==(f['width'],f['height']),p
            im.draft('RGB',(W//4,H//4));pix=np.asarray(im,dtype=np.int16)
        h,w=pix.shape[:2];r,g,b=pix.transpose(2,0,1)
        masks=np.stack([(r>g+40)&(r>b+32),(g>r+10)&(g>b+10),(b>g+6)&(b>r+15),np.maximum.reduce([r,g,b])<110],axis=-1)
        union=np.zeros((h,w),bool);boxes=[]
        for name,kind,box in f['regions']:
            x1,y1,x2,y2=box
            roi=np.s_[max(0,int(y1*h/H)):min(h,int(np.ceil(y2*h/H))),max(0,int(x1*w/W)):min(w,int(np.ceil(x2*w/W)))]
            union[roi]=True
            vals=masks[roi].reshape(-1,4)
            if not len(vals):raise ValueError(name)
            fractions=vals.mean(0).round(6).tolist()
            regions.append([p,name,kind,*box,*fractions])
            boxes.append([kind,*box,*fractions])
        for a,b,c in f['label_links']:links.append([p,a,b,c])
        counts=Counter(r[1] for r in f['regions'])
        rgb=masks[union].mean(0).round(6).tolist() if union.any() else [None]*4
        ys,xs=np.where(union)
        cells=[]
        if len(ys):
            zone=(ys-ys.min())*8//(ys.max()-ys.min()+1)*8+(xs-xs.min())*8//(xs.max()-xs.min()+1)
            hist=np.stack([np.bincount(zone,minlength=64),*[np.bincount(zone,weights=masks[union][:,k],minlength=64) for k in range(4)]],axis=1).astype(int)
            assert hist[:,0].sum()==len(ys)
            for i,v in enumerate(hist):grid.append([p,i//8,i%8,*v])
            cells=hist.tolist()
        lab=labels.get(p,[0,*['?']*5,''])
        seq=''.join(str(v[2]) for v in stars[p])
        text=[[prof[k,p][c] for c in ('Q','D','Sq','Sd','Pq','Pd')] for k in ('ZL','IT')]
        src=os.path.relpath(path,D)
        pages.append([p,f['quire'],f['bifolio'],f['hand'],f['section'],W,H,counts['drawing'],counts['paint'],len(ys),*rgb,*lab[:-1],len(seq) or None,seq or None,*text[0],*text[1],f['service'],src,hashlib.sha256(path.read_bytes()).hexdigest()])
        view[p]=dict(src=src,url=f['service'],w=W,h=H,boxes=boxes,cells=cells,lab=lab,stars=stars[p],text=text,color=rgb)
    save('pages','page quire sheet hand section width height drawing paint samples red green blue dark raters heads blueHead redHead sides root stars fill ZLQ ZLD ZLSq ZLSd ZLPq ZLPd ITQ ITD ITSq ITSd ITPq ITPd service source sha256',pages)
    save('regions','page region kind x1 y1 x2 y2 red green blue dark',regions)
    save('cells','page row col samples red green blue dark',grid)
    save('links','page label region confidence',links)
    save('stars','page row nearest filled',[[p,*s] for p in stars for s in stars[p]])
    (D/'data.json').write_text(json.dumps(view,ensure_ascii=False))
    print(len(view),len(labels),len(regions),len(grid),len(links))
if __name__=='__main__':main()
