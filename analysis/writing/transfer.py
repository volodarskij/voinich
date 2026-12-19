"""Test transfer to glyph boxes made by a different method, on the same Yale images.
Source: J. Simone, Voynich Explorer data v1 (v1.3.1), Ryan Allen, Voynich glyph map.
See FORM_PLAN.md and sources.tsv, VG / VA / VL. Use OPENBLAS_NUM_THREADS=1.
"""
from forms import *
from sensitivity import run
from zipfile import ZipFile
import json
def archive(path):
    f=path/'explorer.zip'
    assert sha256(f.read_bytes()).hexdigest()=='ab1a2a3d9d559a04412c9c694636c92eedcbcd67dcf467a6bf56312b5af59fc6'
    return ZipFile(f)
def overlap(rect,refs):
    x,y,x1,y1=rect;w=x1-x;h=y1-y;cx=x+w/2;cy=y+h/2
    hit=False
    for a,b,u,v in refs:
        area=max(0,min(x1,a+u)-max(x,a))*max(0,min(y1,b+v)-max(y,b))
        if area:hit=True
        if area>=.25*min(w*h,u*v) or a-8<=cx<=a+u+8 and b-8<=cy<=b+v+8:
            return 2
    return int(hit)
def gather(base):
    z=archive(base)
    imgs={s['oid']:s for s in readtab('scans.tsv')}
    hashes={q['oid']:q['sha256'] for q in readtab('timm_scans.tsv')}
    panels={p['panel']:p for p in readtab('panels.tsv') if (4<=int(p['quire'])<=7 or (p['quire']=='8' and p['hand']=='5'))}
    refs=defaultdict(list)
    for r in readtab('timm.tsv'):
        refs[r['oid']].append([int(r[k]) for k in ['x','y','width','height']])
    rows=[]; cut=[];check=Counter()
    for panel,p in panels.items():
        oid=p['oids']
        d=json.loads(z.read('data/v1/folio/'+panel+'.json'))
        assert d['service'].endswith('/'+oid)
        source=image_path(base,imgs[oid])
        assert sha256(source.read_bytes()).hexdigest()==hashes[oid]
        with Image.open(source) as im:a=np.asarray(im.convert('L'))
        assert a.shape==(d['height'],d['width'])
        for j,g in enumerate(d['glyphs']):
            if g[1]=='k':glyph='k';seq=[g]
            elif g[1]=='n' and j>=2 and [r[1] for r in d['glyphs'][j-2:j+1]]==['i','i','n']:
                glyph='iin';seq=d['glyphs'][j-2:j+1]
            else:continue
            if any(r[0]!=g[0] or r[3]!='T1' or not r[2] for r in seq): continue
            word=d['words'][g[0]]
            if d['lines'][word[1]][1]!='P':continue
            xx,yy,xx1,yy1=zip(*(r[2] for r in seq))
            x,y,x1,y1=min(xx),min(yy),max(xx1),max(yy1)
            assert 0<=x<x1<=d['width'] and 0<=y<y1<=d['height']
            k=overlap((x,y,x1,y1),refs[oid])
            check[glyph,k]+=1
            if k==2:continue
            patch=a[y:y1,x:x1]
            if np.percentile(patch,75)<=np.percentile(patch,4):
                raise ValueError((panel,j))
            v,c=cellmeans(patch)
            id=panel+'-'+str(j)
            rows.append(dict(annotation=id,sheet=p['sheet'],quire=p['quire'],hand=p['hand'],panel=panel,glyph=glyph,
                 **{f'b{j}':f'{val:.8f}' for j,val in enumerate(v)},
                 **{tag:f'{val:.6f}' for tag,val in zip(['paper','contrast','width','height'],c)}))
            cut.append(dict(annotation=id,oid=oid,word=word[0],index=j,glyph=glyph,x=x,y=y,width=x1-x,height=y1-y,minor_overlap=k))
    print('before filtering',check,flush=True)
    for prefix in ('transfer','strict'):
        used=[i for i,r in enumerate(cut) if prefix=='transfer' or not r['minor_overlap']]
        write(prefix+'_boxes.tsv',[cut[i] for i in used])
        write(prefix+'_cells.tsv',[rows[i] for i in used])
        print(prefix,Counter((rows[i]['sheet'],rows[i]['glyph']) for i in used),flush=True)
    z.close()
if __name__=='__main__':
    if len(sys.argv)>1:gather(Path(sys.argv[1]))
    for tag in ('transfer','strict'):
        summarize(tag)
        run(tag)
