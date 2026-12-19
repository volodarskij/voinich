"""Compare the sealed answers with the maker's file. No text generation."""
from pathlib import Path
import json, hashlib, csv
base=Path(__file__).resolve().parent
read=lambda p:(base/p).read_bytes()
answers=read("recovery/predictions.json")
assert hashlib.sha256(answers).hexdigest()=="68af7fca315f74cede405d7f01e873705a427d5ba63cb955a02d59c136727efc"
key=json.loads(read('truth/keys.json'))
assert key['sha256']==hashlib.sha256(b''.join(p.read_bytes() for p in sorted((base/'public').glob('*.txt')))).hexdigest()=='4359f41f9a14c24128f1f332cb14300a52292110f40065bf7350e6806704b4d6'
a=json.loads(answers)
assert {k+'.txt' for k in a}==set(key['keys'])
stats={}
with (base/'audit.tsv').open('w') as out:
 tab=csv.writer(out,delimiter='\t',lineterminator='\n')
 tab.writerow(['id','mechanism','message','forecast','matched_bits','matched_blind_bits','status'])
 for i,bits in sorted(a.items()):
    x=key['keys'][i+'.txt']
    s=x['message']
    u=w=0
    r='-'
    if bits is not None:
        assert set(bits)<=set('01') and len(bits)==256
        r=int(bits,2).to_bytes(32,'big').decode('ascii',errors='replace')
        if s:
            hit=[int(j==k) for j,k in zip(bits,''.join(f'{ord(c):08b}' for c in s))]
            u,w=sum(hit),sum(hit[160:])
    result=('exact' if s==r else 'incorrect' if bits else 'missed') if s else ('false' if bits else 'abstained-null')
    stats[result]=stats.get(result,0)+1
    tab.writerow([i,x['op'],s or '-',r,u if s else '-',w if s else '-',result])
print(stats)
