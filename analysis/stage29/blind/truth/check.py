"""Decode the files from the anonymous folder using only rules supplied at run time."""
import collections as co
import hashlib, json, math, re, statistics
from pathlib import Path
BASE = Path(__file__).resolve().parent

def decode(rows,op,params):
    p=params
    i,j=p.get('i',1)-1,p.get('j',1)-1
    bits=[]
    last_end='y'
    for k,row in enumerate(rows):
        if op=='fixed':
            yes=row[j][p['edge']]==p['letter']
        elif op=='twin':
            assert {row[i][:2],row[j][:2]} <= {'ch','sh'}
            assert row[i][1:]==row[j][1:]
            yes=row[i]!=row[j]
        elif op=='rank':
            assert len(row[i])!=len(row[j])
            yes=len(row[i])<len(row[j])
        elif op=='above':
            yes=row[j][-1]==last_end
            last_end=row[i][-1]
        elif op=='hinge':
            yes=dict(zip('ynrl',p['table']))[row[i][-1]]==row[j][0]
        elif op=='walk':
            yes=row[p['route'][k%len(p['route'])]-1].endswith('y')
        else:
            raise ValueError(op)
        bits.append(int(yes)!=bool(p['inv']))
    return bytes(sum(bits[base+t]<<(7-t) for t in range(8)) for base in range(0,len(bits),8))

def gain(rows):
    # Train and test in opposite halves. Compare P(head | position, preceding end)
    # to P(head | position) with 32 pseudo-observations from the latter.
    score=[]
    for train,test in ((rows[:128],rows[128:]),(rows[128:],rows[:128])):
        for j in range(1,8):
            base=co.Counter(row[j][0] for row in train)
            tails=co.Counter(row[j-1][-1] for row in train)
            joint=co.Counter((row[j-1][-1],row[j][0]) for row in train)
            for row in test:
                t,h=row[j-1][-1],row[j][0]
                b=(base[h]+1)/(len(train)+10)
                c=(joint[t,h]+32*b)/(tails[t]+32)
                score.append(math.log2(c/b))
    return statistics.mean(score)

def main():
    keyfile=json.loads((BASE/'keys.json').read_text())
    out=BASE.parent/'public'
    names=sorted(f'{n:02}.txt' for n in range(1,25))
    assert names==sorted(keyfile['keys'])==sorted(f.name for f in out.glob('*.txt'))
    files_hash=hashlib.sha256()
    nbits=0
    gains=[]
    print('file\top\tgroup\tvalid_bytes\tgain_bits\tdecoded')
    for name in names:
        key=keyfile['keys'][name]
        buf=(out/name).read_bytes()
        files_hash.update(buf)
        assert hashlib.sha256(buf).hexdigest()==key['sha256']
        assert re.fullmatch(rb'(?:[a-z]{3,10}(?: [a-z]{3,10}){7}\n){256}',buf)
        rows=[line.split() for line in buf.decode('ascii').splitlines()]
        decoded=decode(rows,key['op'],key['params'])
        assert len(decoded)==32
        valid=sum(x==32 or 65<=x<=90 for x in decoded)
        if key['message'] is not None:
            assert decoded.decode('ascii')==key['message']
            assert valid==32
            nbits+=256
        else:
            assert valid<32
        g=gain(rows)
        gains.append(g)
        print(name,key['op'],key['group'],valid,f'{g:.4f}',decoded.decode('ascii') if valid==32 else decoded.hex(),sep='\t')
    assert files_hash.hexdigest()==keyfile['sha256']
    assert nbits==3072 and min(gains)>0
    print(f'# bits tested {nbits}  gains min={min(gains):.4f} median={statistics.median(gains):.4f} max={max(gains):.4f}')
    print(f'# SHA256 {files_hash.hexdigest()}')
if __name__=='__main__': main()
