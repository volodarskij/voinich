from order import *
import zipfile,json
def refs():
    photo={p:(int(r['image'])-1006000,int(r['width']),int(r['height'])) for r in read('images.tsv') for p in r['pages'].split()}
    with zipfile.ZipFile(B.parent/'stage30/refs/explorer.zip') as f:
        nw=0
        for pg in ['f8v','f3v','f85r2','f66r','f57v','f1r','f16v','f27r','f76r','f116r','f104r','f45v']:
            d=json.loads(f.read('data/v1/folio/'+pg+'.json'));a=[]
            pic,W,H=photo[pg]
            p,q={'f8v':(701,2770),'f3v':(1654,1182),'f66r':(345,1877),'f85r2':(1969,1087)}.get(pg,(W/2,H/2))
            for j,(idx,ch,box,tier,*_) in enumerate(d['glyphs']):
                if not box or ch!='r' or tier!='T1':continue
                w=d['words'][idx];l=d['lines'][w[1]]
                if w[4]!=w[3] or not w[3].endswith('r') or w[3].count('r')!=1:continue
                x,y,r,b=box;tx=x+.32*(r-x);ty=y+.70*(b-y)
                dist=math.hypot(tx-p,ty-q)
                if dist<48 or l[1]!='P':continue
                a.append((dist,w[0],w[3],pic,tx,ty,*box))
            for row in sorted(a)[:4]:
                nw+=1;yield nw,*row
if __name__=='__main__':
    a=list(refs())
    table('control_refs','id distance word spelling page cx cy x y x1 y1',a)
    print(len(a),Counter(r[2].split('.')[0] for r in a))
