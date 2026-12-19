"""Inventory and verify inputs for an offline replication. No downloads."""
from iv import B,FILES,ROOT
import hashlib,csv,sys
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def inventory():
    for k,f in FILES.items():
        loc='data/ZL3b-n.txt' if k=='ZL' else 'analysis/stage27/IT2a-n.txt'
        yield loc,sha(f),'https://www.voynich.nu/data/'+f.name
    yield 'data/ref/latin.txt',sha(ROOT/'data/ref/latin.txt'),'project / Caesar, Bellum Gallicum'
    yield 'analysis/stage29/refs/explorer.zip',sha(B/'refs/explorer.zip'),'https://simoneresearch.com/research/voynich/explorer/voynich-explorer-data-v1.zip'
    yield 'analysis/stage29/pleiades/diagram.jpeg',sha(B/'pleiades/diagram.jpeg'),'https://collections.library.yale.edu/iiif/2/1006196/4490,380,2830,2840/1100,/0/default.jpg'
    for file in sorted(B.rglob('*.jpg')):
        oid,_,box=file.stem.partition('_')
        if box:zone=box+'/full'
        elif 'calendar' in file.parts:zone='full/!1350,1350'
        elif oid in ['1006254','1006266','1006276']:zone='full/900,'
        else:zone='full/1000,'
        yield str(file.relative_to(ROOT)),sha(file),f'https://collections.library.yale.edu/iiif/2/{oid}/{zone}/0/default.jpg'
if __name__=='__main__':
    csvfile=B/'refs'/'inputs.tsv'
    if '--make' in sys.argv:
        with csvfile.open('w') as f:
            tab=csv.writer(f,delimiter='\t',lineterminator='\n')
            tab.writerow(['file','sha256','url'])
            tab.writerows(inventory())
    data=list(csv.DictReader(csvfile.open(),delimiter='\t'))
    for r in data:
        if r['sha256']!=sha(ROOT/r['file']):raise RuntimeError('Changed input '+r['file'])
    print('Inputs verified',len(data))
