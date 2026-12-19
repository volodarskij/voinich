"""Create Yale Image API URLs from verified bounding regions. Requests use the original orientation."""
from extract import readtab,write,Path,sha256,sys
def run(base):
    panels={p['panel']:p for p in readtab('panels.tsv')}
    scans={p['oid']:p for p in readtab('scans.tsv')}
    rows=[];urls={}
    for i,r in enumerate(readtab('sights_notes.tsv')):
        key='V'+str(i+1).zfill(2)
        m=panels[r['panel']];oid=m['oids'];scan=scans[oid]
        x,y,w,h=[int(r[k]) for k in ('x','y','w','h')]
        assert x>=0 and y>=0 and x+w<=int(scan['width']) and y+h<=int(scan['height']),r
        box=','.join(map(str,[x,y,w,h]))
        size="full" if w<=740 else "740,"
        url=f"https://collections.library.yale.edu/iiif/2/{oid}/{box}/{size}/0/default.jpg"
        img='ysight_'+key+'.jpg';urls[img]=url
        rows.append(dict(id=key,panel=r['panel'],category=r['category'],title=r['title'],note=r['note'],
            sheet=m['sheet'],msi=m['msi'],oid=oid,geometry=box,roi=url,image=img,refs='Y3 '+r['refs']))
    write('sights.tsv',rows)
    if all((base/fn).exists() for fn in urls):
        write('sight_images.tsv',[dict(filename=fn,url=url,sha256=sha256((base/fn).read_bytes()).hexdigest()) for fn,url in urls.items()])
    print(len(rows),'regions')
if __name__=="__main__":run(Path(sys.argv[1]))
