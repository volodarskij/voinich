"""Index the unmodified thumbnail URLs supplied by Yale, via the IIIF manifest."""
import json,sys,hashlib
from dossier import rows
from extract import write,Path

def make(folder):
    src=next(k for k in rows('inputs') if k['filename']=='yale.json')
    manifest=(folder/src['filename']).read_bytes()
    assert hashlib.sha256(manifest).hexdigest()==src['sha256']
    obj=json.loads(manifest)
    results=[]
    for scan,c in zip(rows('scans'),obj['items'],strict=True):
        if not scan['panels']:continue
        oid=scan['oid']
        item=c['thumbnail'][0]
        assert item['id']==f"https://collections.library.yale.edu/iiif/2/{oid}/full/!300,300/0/default.jpg"
        results.append(dict(filename='ythumb_'+oid+'.jpg',url=item['id'],oid=oid,
                        w=item['width'],h=item['height'],panels=scan['panels']))
    assert len(results)==204
    write('thumbnails.tsv',results)
    if all((folder/z['filename']).is_file() for z in results):
        checked=[]
        for z in results:
            b=(folder/z['filename']).read_bytes()
            assert b.startswith(b'\xff\xd8') and b.endswith(b'\xff\xd9'),z
            checked.append(dict(filename=z['filename'],url=z['url'],sha256=hashlib.sha256(b).hexdigest()))
        write('thumb_images.tsv',checked)

if __name__=='__main__':make(Path(sys.argv[1]))
