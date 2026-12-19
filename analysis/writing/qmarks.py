"""Location of surviving quire marks. Use the same dimensions, in pixels, for each region."""
from extract import readtab,write,Path,sha256,sys

def run(base):
    panels={p['panel']:p for p in readtab('panels.tsv')}
    scans={p['oid']:p for p in readtab('scans.tsv')}
    rows=[];urls={}
    for r in readtab('qmarks_notes.tsv'):
        key='Q'+r['quire'].zfill(2)
        m=panels[r['panel']];oid=m['oids'];scan=scans[oid]
        assert m['quire']==r['quire']
        w,h=360,220
        x,y=int(r['cx'])-w//2,int(r['cy'])-h//2
        assert x>=0 and y>=0 and x+w<=int(scan['width']) and y+h<=int(scan['height']),r
        box=','.join(map(str,[x,y,w,h]))
        url=f"https://collections.library.yale.edu/iiif/2/{oid}/{box}/full/0/default.jpg"
        img='yquire_'+key+'.jpg';urls[img]=url
        rows.append(dict(id=key,**r,sheet=m['sheet'],oid=oid,geometry=box,roi=url,image=img,description=m['page_notes'].split('#')[0],refs='Y3 PAGES ORDER'))
    write('qmarks.tsv',rows)
    if all((base/fn).exists() for fn in urls):
        write('qmark_images.tsv',[dict(filename=fn,url=url,sha256=sha256((base/fn).read_bytes()).hexdigest()) for fn,url in urls.items()])
    print(len(rows),'regions')
if __name__=="__main__":run(Path(sys.argv[1]))
