"""Write disjoint text-only files and annotation files for post hoc analysis."""
from pathlib import Path
import sys,csv
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'stage30'))
from iv import read
sys.path.pop(0)

def write(path,rows):
    with open(path,'w',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(rows)

def run():
    for ed in ('ZL','IT'):
        src=[r for r in read(ed) if r.kind=='P0' and all(r.words) and not set(r.cuts)-{'.',','}]
        for group in ('train','test'):
            rows=[r for r in src if (r.q=='T')==(group=='test')]
            assert len({r.name for r in rows})==len(rows)
            raw=[dict(id=r.name,text=''.join(r.words)) for r in rows]
            gold=[dict(id=r.name,words=' '.join(r.words),cuts=''.join(r.cuts)) for r in rows]
            assert all(len(r.cuts)+1==len(r.words) for r in rows)
            write(HERE/f'data/{ed}_{group}.tsv',raw)
            write(HERE/f'data/{ed}_{group}_gold.tsv',gold)
            print(ed,group,len(rows),sum(len(r['text']) for r in raw))
if __name__=='__main__':run()
