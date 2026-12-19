"""Static, file://-safe research viewer, local or standalone."""
from catalog import *
import base64
A=BASE/'atlas'
EMBED=ROOT/'Войнич_атлас_правок.html'
def dataset(inline=False):
    items=read(OUT/'catalog.tsv')
    img={}
    digest={r['id']:r for r in read(OUT/'images.tsv')}
    for r in read(OUT/'regions.tsv'):
        name=r['id'];f=MEDIA/(name+'.jpg')
        assert f.exists() and sha(f)==digest[name]['sha256'] and r['url']==digest[name]['url']
        with Image.open(f)as im:assert im.size==(int(r['width']),int(r['height']))
        r['src']='data:image/jpeg;base64,'+base64.b64encode(f.read_bytes()).decode() if inline else 'yale/'+f.name
        r['full']=url(r['p']);r['read']=word(r['word'])[3] if r['word'] else ''
        img[name]=r
    lookup={r['page']:r for r in read(OUT/'coverage.tsv')}
    def names(s):
        return [dict(p=p,h=lookup[p]['hand'],sheet=lookup[p]['bifolium'],url=lookup[p]['url']) for p in s.split(',')]
    rows=[dict(label=r['model'],count=r['N'],near=names(r['closest']),r3=r['h3'],r5=r['h5'])for r in read(OUT/'distance_audit.tsv')if r['p']=='f65v']
    sub=[dict(label=r['scenario'],near=names(r['closest']),r3=r['r3'],r5=r['r5'])for r in read(OUT/'line_resample.tsv')if r['model']=='main'and r['scenario']!='repeat']
    rev={r['id']:r for r in read(OUT/'reverse.tsv')}
    msi=[dict(word=r['word'],g=r['g'],j=r['j'],c=float(r['c4']))for r in read(OUT/'spectra.tsv')if r['region']=='all']
    bits={k:fol('f65v')['lines'][k-1][3]for k in range(1,7)}
    tall=[r for r in read(OUT/'leaf_index.tsv')if r['p']=='f65v' and r['g'] in ('k','t','n')]
    return dict(cases=items,photos=img,ranks=rows,drop=sub,reverse=rev,msi=msi,boxes=bits,high=tall)
def run(inline=True):
    tmpl=(A/'template.html').read_text()
    for flag in ([False,True]if inline else[False]):
        out=EMBED if flag else A/'index.html'
        code=json.dumps(dataset(flag),ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
        out.write_text(tmpl.replace('/*DATA*/',code))
        print(out.name,out.stat().st_size)
if __name__=='__main__':run()
