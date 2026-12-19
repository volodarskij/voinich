"""Locate the union of possible pe/fe readings. Coordinates follow Allen/Simone + visual checks."""
from transfer import archive
from extract import readtab,write,Path,sha256,sys,json
def run(base):
    z=archive(base)
    L=readtab("rare_notes.tsv");out=[]
    src=[{l[1:l.index(',')]:l for l in (base/fn).read_text().splitlines() if l.startswith('<f') and ',' in l.split('>')[0]} for fn in ['ZL3b-n.txt','IT2a-n.txt']]
    for i,a in enumerate(L):
        loc=a['locus'];pp=loc.split('.')[0];d=json.loads(z.read('data/v1/folio/'+pp+'.json'))
        n=list(map(int,a["words"].split('-')));ids=[loc+'.w'+str(k) for k in range(n[0],n[-1]+1)]
        box=[w[2] for w in d['words'] if w[0] in ids]
        assert a["zl_form"] in src[0][loc] and (a["it_form"] in src[1][loc] if loc in src[1] else not a["it_form"])
        if loc=='fRos.42':
            assert box==[None]
            # ZL places Petersen's 7:2 in the NE rosette. Estimated from the three sectors of the T-O.
            box=[[7210,210,7590,555]]
        assert all(box),loc
        x,y,x1,y1=zip(*box)
        up=90 if loc=='f66v.9' else 30
        geo=','.join(str(v) for v in [min(x)-56,min(y)-up,max(x1)-min(x)+112,max(y1)-min(y)+up+30])
        out.append(dict(id=f'R{i+1:02}',panel=pp,**a,oid=d['service'].split('/')[-1],geometry=geo,image=f'yrare_{i+1:02}.jpg',roi=d['service']+'/'+geo+'/full/0/default.jpg',refs='D22 ZL IT VA VG Y3'))
    z.close()
    write('rare.tsv',out)
    if all((base/v['image']).exists() for v in out):
        write('rare_images.tsv',[dict(filename=v['image'],url=v['roi'],sha256=sha256((base/v['image']).read_bytes()).hexdigest()) for v in out])
if __name__=="__main__":run(Path(sys.argv[1]))
