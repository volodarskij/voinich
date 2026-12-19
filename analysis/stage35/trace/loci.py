from pathlib import Path
import sys
sys.path.insert(0,'..')
from source import *
pages=set(x.stem for x in Path('scans').glob('*.json'))
write('loci.tsv',[dict(book=book,line=r.name,hand=r.hand,typ=r.kind,start=int(r.start),end=int(r.end),words='|'.join(r.words),cuts='|'.join(r.cuts),raw=r.raw) for book in ['ZL','IT'] for r in read(book) if r.p in pages])
