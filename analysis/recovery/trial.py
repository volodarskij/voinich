"""Fresh unpaired trial, in an isolated folder. No access to reader programs."""
from pathlib import Path
import sys, hashlib, os
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'hidden/writer'))
from generate import METHODS, phrase_packet, generate, lines, table

def build(source):
    text=(ROOT/'private/phrases.txt').read_text().splitlines()
    past=sum([(ROOT.parent/'hidden/private'/s).read_text().splitlines() for s in ('phrases.txt','novel.txt')],[])
    assert len(set(text))==len(text)==160 and not set(text)&set(past)
    assert all(15<=len(x.encode())<=30 for x in text)
    assert len(source)==32+200*35
    rng=np.random.default_rng(int.from_bytes(source[:32],'big'))
    rng.shuffle(text)
    entries=[]
    for group in range(40):
        for method in METHODS:
            entries.append(dict(id=rng.bytes(8).hex(),lang='AB'[group//20],block=group,
                          method=method,message=text.pop() if method!='none' else ''))
    assert not text
    rng.shuffle(entries)
    truth=[]
    pads=[]
    for j,r in enumerate(entries):
        pad=source[32+j*35:32+(j+1)*35]
        pads.append(dict(id=r['id'],pad=pad.hex()))
        sample=rng.bytes(64)
        packet=phrase_packet(r['message'],sample) if r['message'] else sample
        if r['method'].endswith('_pad'):
            packet=bytes(a^b for a,b in zip(packet,pad))+packet[35:]
        r['source']=packet
        truth.append(dict(**{k:v for k,v in r.items() if k!='source'},packet=packet[:35].hex()))
    texts=generate(entries,rng)
    assert len({r['id'] for r in texts})==200
    return {'public/test.jsonl':lines(texts),'private/truth.tsv':table(truth),'private/pads.tsv':table(pads)}

if __name__=='__main__':
    source=ROOT/'private/random.bin'
    if '--create' in sys.argv:
        with source.open('xb') as f:f.write(os.urandom(32+200*35))
    for name,payload in build(source.read_bytes()).items():
        if '--create' in sys.argv:
            with (ROOT/name).open('xb') as stream:stream.write(payload)
        else:
            assert (ROOT/name).read_bytes()==payload
        print(hashlib.sha256(payload).hexdigest(),name)
