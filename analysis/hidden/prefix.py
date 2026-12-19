"""Descriptive follow-up. Count complete words needed for the unpadded message plus its checksum."""
from pathlib import Path
import csv
import json
from statistics import median

ROOT=Path(__file__).resolve().parent
def measure():
    html=(ROOT.parents[1]/'Войнич_сообщения.html').read_text()
    trials=json.loads(html.split('const data=',1)[1].split('\n',1)[0])['study']
    with (ROOT/'private/truth.tsv').open() as stream:
        truth={r['id']:r for r in csv.DictReader(stream,delimiter='\t')}
    for block,variants in enumerate(trials):
        for mode,page in variants.items():
            r=truth[page['id']]
            assert mode==r['method'] and int(r['block'])==block
            if mode=='none':continue
            bits=8*(5+len(r['message'].encode()))
            if mode.startswith('parity'):
                words=bits
                raw=''.join(str('oeaydiklrtnqshcpfmg'.index(w[0])%2) for w in page['words'][:bits])
                payload=int(raw,2)
            else:
                lo,hi=0,2**512
                steps=0
                cuts=page['cuts']
                for words,word in enumerate(page['words'],1):
                    for _ in range(len(word)+1):
                        l,h,total=cuts[3*steps:3*steps+3]
                        width=hi-lo
                        hi=lo+width*h//total
                        lo+=width*l//total
                        steps+=1
                        if (lo>>(512-bits))==((hi-1)>>(512-bits)):break
                    else:continue
                    break
                assert (lo>>(512-bits))==((hi-1)>>(512-bits))
                payload=lo>>(512-bits)
            data=payload.to_bytes(bits//8,'big')
            if mode.endswith('_pad'):
                data=bytes(a^b for a,b in zip(data,bytes.fromhex(page['pad'])))
            from zlib import crc32
            assert data[0]==len(data)-5 and data[1:-4]==r['message'].encode()
            assert int.from_bytes(data[-4:],'big')==crc32(data[1:-4])
            yield dict(block=block,id=page['id'],method=mode,bits=bits,words=words)

if __name__=='__main__':
    rows=list(measure())
    assert len(rows)==256
    with (ROOT/'prefix.tsv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for mode in ('parity','interval','parity_pad','interval_pad'):
        found=[x['words'] for x in rows if x['method']==mode]
        print(mode,len(found),min(found),median(found),max(found))
