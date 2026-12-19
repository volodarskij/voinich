from pathlib import Path
import sys
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B.parent/'overlap'))
from shared import A,LEX,check,json,csv,re,Counter,defaultdict,SUF,ALT
P='ch sh k lk ok qok ot qot'.split()
C=list(csv.DictReader((B.parent/'overlap/rectangles.tsv').open(),delimiter='\t'))
S=sorted({r['ending'] for r in C if r['rows']=='8'})
assert len(S)==22
parse={p+s:(i,j) for i,p in enumerate(P) for j,s in enumerate(S)}
assert len(parse)==176
addr={a:w for g in json.loads((LEX / check.P).read_text()) for p in g for a,w in p.items()}
def fol(a):return re.match('f[0-9]+',a)[0]
skip={fol(a) for a in addr}
def sources():
    maps={z:{r.name:r for r in check.c.iv.read(z) if r.kind.startswith('P')} for z in ('ZL','IT')}
    assert len(skip)==11
    yield 'open56',addr
    for z,b in maps.items():
        yield z,{a:r.words for a,r in b.items() if fol(a) not in skip}
    common={}
    for a,r in maps['ZL'].items():
        if fol(a) in skip or a not in maps['IT']:continue
        w=maps['IT'][a].words
        if len(r.words)==len(w):common[a]=[u if u==v else '' for u,v in zip(r.words,w)]
    yield 'strict',common
def observations(lines):
    for a,row in lines.items():
        for k,w in enumerate(row):
            if w not in parse:continue
            u,v=parse[w]
            place='first' if k==0 else 'last' if k==len(row)-1 else 'middle'
            prev=row[k-1] if k else ''
            left='?' if not prev or '?' in prev else ('y' if prev.endswith('y') else 'other')
            yield a.split('.')[0],place,left,u,v
def write(name,header,rows):
    with (B/name).open('w',encoding='utf-8',newline='') as f:
        csv.writer(f,delimiter='\t',lineterminator='\n').writerows([header.split(),*rows])
