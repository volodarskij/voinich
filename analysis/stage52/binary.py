import csv,json,sys
from pathlib import Path
D=Path(__file__).resolve().parent
schema=json.loads((D/'schema.json').read_text())
def decode(raw):
    s=''.join(f'{v:08b}' for v in raw)
    d={}
    for k,a in schema['fields'].items():
        i=a['offset'];v=int(s[i:i+a['width']],2)
        d[k]=next(key for key,n in a['codes'].items() if v==n) if a['codes'] else v
    i=schema['header_bits'];j=i+5*d['symbols']
    assert 0<=len(s)-j<8 and '1' not in s[j:]
    d['text']=''.join(schema['alphabet'][int(s[a:a+5],2)] for a in range(i,j,5))
    return d
if len(sys.argv)==1:
    with (D/'lines.bin').open('wb') as out,(D/'index.tsv').open('w') as f:
        t=csv.writer(f,delimiter='\t',lineterminator='\n')
        t.writerow(['book','address','byte_offset','bytes'])
        for r in csv.DictReader((D/'records.tsv').open(),delimiter='\t'):
            s=r['record'];n=(len(s)+7)//8
            raw=int(s.ljust(n*8,'0'),2).to_bytes(n,'big')
            assert all(str(v)==r[k] for k,v in decode(raw).items())
            t.writerow([r['book'],r['address'],out.tell(),n])
            out.write(raw)
else:
    book,name=sys.argv[1:]
    with (D/'lines.bin').open('rb') as f:
        for r in csv.DictReader((D/'index.tsv').open(),delimiter='\t'):
            if (r['book'],r['address'])==(book,name):
                f.seek(int(r['byte_offset']))
                print(json.dumps(decode(f.read(int(r['bytes']))),ensure_ascii=False,indent=2))
                break
        else:raise SystemExit('Адрес отсутствует в этой транскрипции')
