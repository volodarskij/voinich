from extract import *
v=json.loads((D/'data.json').read_text())
stars=[]
for p,o in v.items():
    if not o['stars']:continue
    scan=o['url'].split('/')[-1]
    src=D.parent/'stage29/images'/(scan+'.jpg')
    with Image.open(src) as im:
        im.load()
        z=[r for r in read('../stage29/images/centres.tsv') if r['scan']==scan]
        assert len(z)==len(o['stars'])
        for a,t in zip(o['stars'],z):
            x,y=int(t['x']),int(t['y'])
            rgb=np.asarray(im)[y-3:y+4,x-3:x+4,:3].mean((0,1)).round(1).tolist()
            a.extend([round(x*o['w']/im.width),round(y*o['h']/im.height),*rgb])
            stars.append([p,*a])
save('centres','page row nearest filled x y R G B',stars)
for bit in [0,1]:
    a=[s[-2] for s in stars if s[3]==bit]
    print(bit,len(a),min(a),np.median(a),max(a))
(D/'viewer.html').write_text((D/'template.html').read_text().replace('DATA_HERE',json.dumps(v,ensure_ascii=False)))
