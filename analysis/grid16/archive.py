from pathlib import Path
import re,csv,json,hashlib,struct,sys
D=Path(__file__).resolve().parent
A=D/'archive';A.mkdir(exist_ok=True)
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read,FILES
sources={**FILES,'LSI':D.parent/'stage41/source/LSI.txt','V101':D.parents[1]/'data/voyn_101.txt'}
view={};manifest={}
for name,path in sources.items():
    raw=path.read_bytes()
    chunks=raw.splitlines(keepends=True)
    vocab={};ids=[];offsets=[];page='intro';lines=[]
    for i,line in enumerate(chunks,1):
        m=re.match(rb'<(f?\d+[rv]\d?)(?=[.>,])',line)
        if m:page=m[1].decode()
        tokens=re.findall(rb'[A-Za-z0-9]+|[ \t]+|\r\n|.',line,re.S)
        seq=[vocab.setdefault(t,len(vocab)) for t in tokens]
        assert b''.join(tokens)==line
        offsets.append([i,page,len(ids),len(seq),line.hex()])
        ids.extend(seq)
        lines.append([page,seq])
    assert len(vocab)<=65536
    (A/(name+'.bin')).write_bytes(struct.pack('>'+str(len(ids))+'H',*ids))
    dictionary=[t.hex() for t in vocab]
    (A/(name+'.json')).write_text(json.dumps(dictionary))
    with (A/(name+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t');out.writerow(['line','page_hint','offset16','count','raw_hex']);out.writerows(offsets)
    manifest[name]=dict(source=str(path.relative_to(D.parents[1])),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),lines=len(lines),tokens=len(ids),types=len(vocab))
    view[name]=[dictionary,lines]
    print(name,manifest[name])
(A/'manifest.json').write_text(json.dumps(manifest,indent=2))
words=sorted({w for b in FILES for r in read(b) for w in r.words if w})
ids={w:i for i,w in enumerate(['']+words)}
assert len(ids)<=65536
with (A/'words.tsv').open('w') as f:
    out=csv.writer(f,delimiter='\t');out.writerow(['id','word','bits'])
    for w,i in ids.items():out.writerow([i,w or '?',format(i,'016b')])
with (A/'eva.tsv').open('w') as f:
    out=csv.writer(f,delimiter='\t');out.writerow('book address kind quire lang hand illustration marker start end word16 cuts'.split())
    for b in FILES:
        for r in read(b):
            out.writerow([b,r.name,r.kind,r.q,r.lang,r.hand,r.ill,r.marker,int(r.start),int(r.end),''.join(format(ids[w],'04X') for w in r.words),json.dumps(r.cuts)])
print('words',len(words))
(D/'viewer.html').write_text((D/'full.template').read_text().replace('DATA_HERE',json.dumps(view,separators=(',',':'))).replace('GRID_HERE',(D/'grid.json').read_text()))
