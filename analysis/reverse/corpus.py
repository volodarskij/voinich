"""One fixed layout shared by generators. No observation on a test page is needed for sampling."""
from pathlib import Path
import json,re,sys,csv
from itertools import groupby
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'books'
FOLDS=('T','MA','GFDON','CEBHSQIJ')
ABC='oeaydiklrtnqshcpfmg'
sys.path.insert(0,str(ROOT.parent/'stage30'))
from iv import read

def pages(ed='ZL'):
    out=[]
    for pid,block in groupby((r for r in read(ed) if r.kind=='P0'),lambda r:r.p):
        block=list(block)
        h=block[0]
        out.append(dict(id=pid,q=h.q,lang=h.lang,hand=h.hand,ill=h.ill,
            lines=[dict(id=r.name,head=r.start,end=r.end,words=list(r.words)) for r in block]))
    assert len(set(r['id'] for r in out))==len(out)==203 and set(r['q'] for r in out)==set(''.join(FOLDS))
    return out

def layout(ps):
    return [dict(p,lines=[dict(r,words=['*' if w else '' for w in r['words']]) for r in p['lines']]) for p in ps]

def actual(ps):
    return {p['id']:[r['words'][:] for r in p['lines']] for p in ps}

def validate(ps,book):
    assert set(book)=={p['id'] for p in ps}
    for p in ps:
        rows=book[p['id']]
        assert len(rows)==len(p['lines'])
        for line,row in zip(p['lines'],rows):
            assert len(line['words'])==len(row)
            for x,y in zip(line['words'],row):
                assert bool(x)==bool(y) and isinstance(y,str) and not set(y).difference(ABC),(x,y)
def save(ed,model,seed,book):
    ps=layout(pages(ed))
    validate(ps,book)
    dst=OUT/ed/model
    dst.mkdir(parents=True,exist_ok=True)
    file=dst/f'{seed:02}.json'
    temp=file.with_suffix('.tmp')
    temp.write_text(json.dumps({p['id']:book[p['id']] for p in ps},ensure_ascii=False,separators=(',',':'))+'\n')
    temp.replace(file)
def read_book(ed,model,seed):
    return json.loads((OUT/ed/model/f'{seed:02}.json').read_text())
def write(file,rows):
    with open(file,'w') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
if __name__=='__main__':
    for ed in ['ZL','IT']:
        ps=pages(ed)
        validate(layout(ps),actual(ps))
        print(ed,len(ps))
