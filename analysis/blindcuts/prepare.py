"""Keep line ends, exclude gaps and illegible readings, never pass internal spaces to training."""
from pathlib import Path
import csv,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage30'))
from iv import read

def write(path,rows):
    with open(path,'w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(rows)

def run():
    stats=[]
    for ed in ['ZL','IT']:
        for group in ['train','test']:
            src=[r for r in read(ed) if r.kind=='P0' and (r.q=='T')==(group=='test')]
            take=[r for r in src if all(r.words) and not set(r.cuts)-{'.',','}]
            assert len({r.name for r in take})==len(take)
            assert all(len(r.cuts)+1==len(r.words) for r in take)
            data=[dict(id=r.name,text=''.join(r.words)) for r in take]
            write(D/f'data/{ed}_{group}.tsv',data)
            if group=='test':
                write(D/f'data/{ed}_gold.tsv',[dict(id=r.name,words=' '.join(r.words),cuts=''.join(r.cuts)) for r in take])
            stats.append(dict(ed=ed,group=group,src=len(src),used=len(take),pages=len(set(r.p for r in take)),
                     chars=sum(len(r['text']) for r in data)))
    write(D/'data/counts.tsv',stats)
if __name__=='__main__':run()
