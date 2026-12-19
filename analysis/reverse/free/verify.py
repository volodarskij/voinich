"""Independent checks for the rendered book, without Torch."""
import sys,json,csv
from pathlib import Path
from itertools import groupby
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from corpus import pages, ABC
book = json.loads((HERE/'book.json').read_text())
with (HERE/'layout.tsv').open() as f:
    rows = list(csv.DictReader(f,delimiter='\t'))
assert list(book)==[f'{g}{i:02d}' for g in 'ab' for i in range(1,17)]
grids = set()
texts = (HERE/'book.txt').read_text().rstrip().split('\n\n\n')[1:]
groups = [(pid,list(block)) for pid,block in groupby(rows,lambda r:r['page'])]
assert [pid for pid,block in groups]==list(book) and len(texts)==len(book)
for (pid,block),txt in zip(groups,texts):
    title,*paragraphs = txt.split('\n\n')
    assert title==f'[{pid}]'
    actual = [line.split() for para in paragraphs for line in para.splitlines()]
    assert actual==book[pid] and len(block)==len(actual)
    assert all(w and set(w)<=set(ABC) for row in actual for w in row)
    n = 0
    for i,(r,line) in enumerate(zip(block,actual)):
        assert int(r['line'])==i+1 and r['lang']==pid[0].upper() and len(line)==int(r['words'])>0
        assert int(r['head'])==(i==0 or bool(int(block[i-1]['end'])))
        n += int(r['head'])
        assert n==int(r['paragraph'])
    assert block[-1]['end']=='1' and len(paragraphs)==n
    assert [len(p.splitlines()) for p in paragraphs]==[len(list(b)) for _,b in groupby(block,lambda r:r['paragraph'])]
    grids.add(tuple(map(len,actual)))
original = {tuple(len(r['words']) for r in p['lines']) for p in pages('ZL')}
print('Pages, paragraphs, lines, words',len(book),sum(int(r['head']) for r in rows),len(rows),sum(int(r['words']) for r in rows))
print('Unique width sequences',len(grids),'overlap with ZL',len(grids & original))
assert len(grids)==32 and not grids & original
print('OK')
