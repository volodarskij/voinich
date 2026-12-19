"""Join human inspection with independent scan registration. All coordinates are approximate."""
from pathlib import Path
import sys, hashlib
from extract import readtab,write,ROOT

def run(base):
    panels={p['panel']:p for p in readtab('panels.tsv')}
    first={a['pdf_page']:a for a in readtab('micro_matches.tsv') if a['rank']=='1'}
    table={a['id']:a for a in readtab('mccrone_eds.tsv')}
    labels={a['pdf_page']:a for a in readtab('fields_notes.tsv')}
    results=readtab('angles.tsv')
    second={a['pdf_page']:a['mean'] for a in results if a['rank']=='2'}
    rows=[]; urls=[]
    for a in results:
        if a['rank']!='1':continue
        p=a['pdf_page']; v=labels[p]
        b=first[p]
        px=int(b['x'])+int(b['width'])/2; py=int(b['y'])+int(b['height'])/2
        x=int(a['cx']);y=int(a['cy'])
        same=(a['oid']==b['oid'] and ((px-x)**2+(py-y)**2)<36**2)
        url=f"https://collections.library.yale.edu/iiif/2/{a['oid']}/{x-222},{y-148},444,296/full/0/default.jpg"
        fn='yfield'+p+'.jpg'
        urls.append((fn,url))
        for sm in a['samples'].split(','):
            c=table[sm]; panel=panels[v['panel']]
            assert panel['side']==c['folio'] and a['oid'] in panel['oids'].split(',')
            rows.append(dict(sample=sm,side=c['folio'],panel=v['panel'],locus=v['locus'],oid=a['oid'],
                status='вероятно' if sm=='7' else 'совпадает',pdf_page=p,cx=x,cy=y,
                width=a['width'],height=a['height'],rotation_deg=a['rotation_deg'],score=a['mean'],
                alternative=second[p],same_without_rotation=int(same),note=v['note'],
                micro=a['micro'],roi=url,source=fn))
    urls.append(('yfield16note.jpg','https://collections.library.yale.edu/iiif/2/1006277/0,0,2500,1350/900,/0/default.jpg'))
    row={k:'' for k in rows[0]}
    row.update(sample='16',side='f116v',status='не установлено',oid='1006277',
      note='На f116v место по указанным расстояниям ниже строк. Изображение показывает верх всей стороны без привязки к точке. Нет микрофото.',
      roi=urls[-1][1],source=urls[-1][0])
    rows.append(row)
    rows.sort(key=lambda v:int(v['sample']))
    assert [r['sample'] for r in rows]==list(map(str,range(1,21)))
    write('fields.tsv',rows)
    write('fields_images.tsv',[dict(filename=f,url=url,sha256=hashlib.sha256((base/f).read_bytes()).hexdigest()) for f,url in urls])
    print('fields',len(first),'same center, both passes',sum(int(r['same_without_rotation']) for r in {row['pdf_page']:row for row in rows if row['pdf_page']}.values()))
if __name__=='__main__':run(Path(sys.argv[1]))
