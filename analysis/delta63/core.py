"""Common local inputs. Do not write to the previous stages."""
import csv,json,gzip,itertools,re,sys,unicodedata,random,os,hashlib
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
A=ROOT.parent
OUT=ROOT/'out'
sys.path.insert(0,str(A/'plain62'))
import bank, east
iv=bank.old.iv
ABC='oeaydiklrtnqshcpfmg'
def tsv(path,columns,data):
    if isinstance(path,str):path=OUT/path
    with path.open('w',encoding='utf-8',newline='') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow(columns.split());out.writerows(data)
def read_tsv(p):
    with p.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def simple(s):
    s=s.lower().replace('ß','ss').replace('æ','ae').replace('œ','oe').replace('ſ','s')
    return re.sub('[^a-z]','',unicodedata.normalize('NFKD',s))
def make():
    d={}
    with patch.object(bank,'write'):
        for name,s in bank.sources().items():
            d['west.'+name]=s
        for name,s in east.encoded().items():d['heb.'+name]=s
    for record in json.loads((A/'stage31/german/articles.json').read_text()):
        d['herb.'+record['id']]=simple(record['text'])
    recipes=defaultdict(list)
    with gzip.open(A/'stage35/history/rows.jsonl.gz','rt') as f:
        for line in f:
            manuscript,number,folio,address,words=json.loads(line)
            recipes[manuscript].extend(w[0] for w in words)
    for k,ls in recipes.items():d['recipe.'+k]=simple(' '.join(ls))
    for j,item in enumerate(read_tsv(A/'plain62/binary/targets.tsv')[::24]):
        if item['source']=='manual':d[f'manual.{j}']=item['text']
    assert all(re.fullmatch('[a-z]+',s) for s in d.values())
    return d
def pages(v='ZL',shuffle=0):
    rng=random.Random(6318+shuffle)
    data=defaultdict(list)
    for row in iv.read(v[:2],join=v.endswith('+')):
        if row.kind[0]!='P':continue
        words=row.words.copy()
        if shuffle:
            out=[]
            for keep,block in itertools.groupby(words,bool):
                l=list(block)
                if keep:
                    a=rng.randint(1,3)
                    blocks=[l[:a]]+[l[i:i+3] for i in range(a,len(l),3)]
                    rng.shuffle(blocks);l=list(itertools.chain(*blocks))
                out.extend(l)
            assert Counter(out)==Counter(words)
            words=out
        data[row.p].append((row,words))
    return data
def segments(v='ZL',shuffle=0):
    for p,lines in pages(v,shuffle).items():
        text='';loc=[]
        for r,words in lines:
            for j,w in enumerate(words):
                for i,c in enumerate(w or '|'):
                    text+=c
                    loc.append(f'{r.name}:{j+1}.{i+1}')
        offset=0
        for t in text.split('|'):
            if len(t)>=19:yield (p,offset,t,loc[offset:offset+len(t)])
            offset+=len(t)+1
def seqfile(path,seqs):
    with path.open('w') as f:
        for s in seqs:f.write(s+'\n')
def prepare():
    lib=make()
    seqfile(ROOT/'corpus/book.txt',lib.values())
    tsv('catalog.tsv','source letters windows19 sha256',[(k,len(s),max(0,len(s)-18),hashlib.sha256(s.encode()).hexdigest()) for k,s in lib.items()])
    for name in sorted(set(k.partition('.')[0] for k in lib)):
        q=[s for k,s in lib.items() if k.startswith(name+'.')]
        print(name,len(q),sum(map(len,q)))
    print('total',len(lib),sum(map(len,lib.values())))
    for name in ('ZL','IT','ZL+','mix1','mix2','mix3'):
        v='ZL' if name.startswith('mix') else name
        parts=list(segments(v,int(name[-1]) if name.startswith('mix') else 0))
        seqfile(ROOT/f'corpus/{name}.txt',(p[2] for p in parts))
        tsv(name+'_segments.tsv','segment page offset start end letters symbols',
            [(i,p,o,loc[0],loc[-1],len(t),len(set(t))) for i,(p,o,t,loc) in enumerate(parts)])
if __name__=='__main__':prepare()
