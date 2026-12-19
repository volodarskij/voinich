"""Fresh unpaired transfer set. Neither the messages nor the page sample repeats."""
from generate import *
def fresh(entropy):
    assert len(entropy)==32+80*35
    phrases=(PRIVATE/'novel.txt').read_text().splitlines()
    past=(PRIVATE/'phrases.txt').read_text().splitlines()
    assert len(set(phrases))==len(phrases)==64 and not set(phrases)&set(past)
    rng=np.random.default_rng(int.from_bytes(entropy[:32],'big'))
    rng.shuffle(phrases)
    entries=[]
    for group in range(16):
        for op in METHODS:
            text=phrases.pop() if op!='none' else ''
            entries.append(dict(id=rng.bytes(8).hex(),lang='AB'[group//8],block=group,method=op,message=text))
    rng.shuffle(entries)
    pads=[]
    for j,r in enumerate(entries):
        pad=entropy[32+j*35:32+(j+1)*35]
        pads.append(dict(id=r['id'],pad=pad.hex()))
        sample=rng.bytes(64)
        pkt=phrase_packet(r['message'],sample) if r['message'] else sample
        if r['method'].endswith('_pad'):
            pkt=bytes(x^y for x,y in zip(pkt,pad))+pkt[35:]
        r['source']=pkt
    texts=generate(entries,rng)
    for r in entries:del r['source']
    return {'public/fresh.jsonl':lines(texts),'private/fresh.tsv':table(entries),'public/fresh_pads.tsv':table(pads)}
if __name__=='__main__':
    ent=PRIVATE/'fresh.bin'
    if '--create' in sys.argv:
        with ent.open('xb') as f:f.write(os.urandom(32+80*35))
    for k,data in fresh(ent.read_bytes()).items():
        if '--create' in sys.argv:
            with (D/k).open('xb') as f:f.write(data)
        else:assert (D/k).read_bytes()==data
        print(hashlib.sha256(data).hexdigest(),k)
