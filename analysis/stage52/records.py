from info import *
from iv52 import FILES
import json
abc=' _oeaydiklrtnqshcpfmg'
def records(b):
    meta={};raw={}
    for s in FILES[b].read_text().splitlines():
        if not s.startswith('<'):continue
        name=re.split('[>,]',s[1:])[0]
        if '.' in name:raw[name]=s
        else:meta[name]=dict(re.findall(r'\$([A-Z])=(\w)',s))
    rows=read(b)
    assert len(rows)==len(raw)==len({r.name for r in rows})
    pages={r.p for r in rows}
    prev=None;glob=0
    for r in rows:
        if r.p!=prev:prev=r.p;par=0;active=False
        if r.start:par+=1;glob+=1;active=True;pos=0
        ispara=active and r.kind.startswith('P')
        if ispara:pos+=1
        m=re.fullmatch(r'f(\d+)([rv])(\d?)',r.p)
        f,side,panel=(int(m[1]),m[2],int(m[3] or 0)) if m else (0,'-',0)
        left=f-(side=='r')
        spread=left if not panel and {f'f{left}v',f'f{left+1}r'}<=pages else 0
        h=meta[r.p]
        t=' '.join(w or '_' for w in r.words)
        d=dict(book=b,folio=f,side=side,panel=panel,spread=spread,ros=int(r.p=='fRos'),
          line=r.line,paragraph=par if ispara else 0,global_par=glob if ispara else 0,
          par_line=pos if ispara else 0,start=int(r.start),end=int(r.end),kind=r.kind,marker=r.marker,
          hand=h.get('H','-'),quire=r.q,language=r.lang,illustration=r.ill,
          **{'tag_'+k:h.get(k,'-') for k in 'PFB CX'.replace(' ','')},
          slots=len(r.words),unknown=r.words.count(''),symbols=len(t))
        if r.end:active=False
        yield r,d,t,raw[r.name]
if __name__=='__main__':
    rows=[row for book in FILES for row in records(book)]
    schema={};offset=0
    for k in rows[0][1]:
        vals={d[k] for r,d,t,s in rows}
        if isinstance(next(iter(vals)),str):
            mapping={v:i+1 for i,v in enumerate(sorted(vals-{'-'}))}
            mapping['-']=0
            if k=='hand':mapping={v:int(v) if v!='-' else 0 for v in sorted(vals)}
            maximum=max(mapping.values())
        else:mapping=None;maximum=max(vals)
        width=max(1,int(maximum).bit_length())
        schema[k]=dict(offset=offset,width=width,codes=mapping)
        offset+=width
    (D/'schema.json').write_text(json.dumps(dict(header_bits=offset,fields=schema,alphabet=abc,unit_bits=5),indent=2))
    out=table('records.tsv','address '+' '.join(schema)+' text header bits record original')
    words=table('words.tsv','book address slot word bits')
    for r,d,t,s in rows:
        header=''
        for k,a in schema.items():
            n=a['codes'][d[k]] if a['codes'] else d[k]
            header+=format(n,f"0{a['width']}b")
        bits=''.join(format(abc.index(c),'05b') for c in t)
        record=header+bits
        assert len(header)==offset and len(record)==offset+5*len(t)
        for k,a in schema.items():
            v=int(record[a['offset']:a['offset']+a['width']],2)
            assert (next(key for key,i in a['codes'].items() if i==v) if a['codes'] else v)==d[k]
        assert ''.join(abc[int(record[i:i+5],2)] for i in range(offset,len(record),5))==t
        out.writerow([r.name,*d.values(),t,header,bits,record,s])
        for i,w in enumerate(t.split(' '),1):
            words.writerow([d['book'],r.name,i,w,''.join(format(abc.index(c),'05b') for c in w)])
    print('header',offset)
    for book in FILES:
        ds=[d for r,d,t,s in rows if d['book']==book]
        print(book,len(ds),sum(d['start'] for d in ds),sum(d['paragraph']>0 for d in ds),sum(d['hand']=='-' for d in ds),len(set(d['spread'] for d in ds)-{0}))
