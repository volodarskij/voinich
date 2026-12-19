"""Decode the error stream using only the supplied model inputs, without source bits."""
import csv
from pathlib import Path
from itertools import groupby

def decode(rows):
    for (family,segment),group in groupby(rows,lambda r:(r['family'],r['segment'])):
        state=0.
        for r in group:
            prediction=int(float(r['offset'])+float(r['beta'])*state>=0)
            bit=int(r['error'])^prediction
            yield r['family'],r['loc'],bit
            state=float(r['alpha'])*state+bit-float(r['mu'])

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    for book in ['ZL','IT']:
        with (root/f'{book}-decay-bits.tsv').open() as source:
            data=list(csv.DictReader(source,delimiter='\t'))
        keys='family segment loc offset beta alpha mu error'.split()
        stripped=({k:r[k] for k in keys} for r in data)
        result=list(decode(stripped))
        assert result==[(r['family'],r['loc'],int(r['z'])) for r in data]
        print(book,len(result),'OK')
