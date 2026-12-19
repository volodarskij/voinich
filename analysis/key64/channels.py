"""One reproducible stream per comparison, output unit and orientation."""
from linguistic import *
import struct,gzip,io,time
sys.path.insert(0,str(D/'edit'))
import paths63 as edits
LETTERS=set('new old revalign delrev kept put take replace replaced leado last edge ed_region remainder inverse_remainder residual right rightmost zero small before oneNew oneOld'.split())
NUMS=set('at cost lag pref suff len posSmall onePos'.split())
REDUCE=bytes.maketrans(b'ABCDEF',b'tkpfcs')
NUM='0123456789abcdefghi'
UNK=255
SEP=b'\xff'
def inputs(name,part):
    if name.startswith('X'):
        fn=B/f'cases/{name}_{part}.json.gz'
        with gzip.open(fn,'rt') as f:return json.load(f)
    if name in ('ZL','IT','ZL+','mix'):
        dat=pages('ZL' if name=='mix' else name,1 if name=='mix' else 0)
        return {p:[w for r,w in ls] for p,ls in dat.items() if ls[0][0].q in SPLIT[part]}
    raise KeyError(name)
def convert(label,channel):
    if label in NUMS:
        return bytes(ord(NUM[z%19]) if z is not None else UNK for z in channel)
    elif label in LETTERS:
        if None not in channel:return ''.join(channel).encode('ascii')
        return ''.join(c if c else 'ÿ' for c in channel).encode('latin-1')
    raise ValueError(label)
def subset_channels(lines,desired=None):
    if desired is not None:
        firsts={k.rsplit('.',1)[0].replace('F.','C.',1) for k in desired}
    for base,pairs in edits.make_paths(lines):
        if desired is not None and base not in firsts:continue
        for chan,data in edits.streams(pairs).items():
            if chan not in LETTERS and chan not in NUMS:continue
            rule=base+'.'+chan
            folded='F'+rule[1:] if rule.startswith('C') and chan in LETTERS else None
            if desired is not None and rule not in desired and folded not in desired:continue
            stream=convert(chan,data)
            if len(stream)>=1:
                if desired is None or rule in desired:yield rule,stream
                if folded and (desired is None or folded in desired):
                    yield folded,stream.translate(REDUCE)
def all_channels(name,part):
    start=time.monotonic();streams=defaultdict(bytearray)
    for i,(p,lines) in enumerate(inputs(name,part).items()):
        for rule,block in subset_channels(lines):
            if len(block)>=5:
                streams[rule].extend(block);streams[rule].append(UNK)
        if i%10==9:print(name,part,i+1,p,round(time.monotonic()-start,1),flush=True)
    return streams
def windows(x):
    return sum(len(t)-4 for t in x.split(SEP) if len(t)>=5)
def translate(x,alphabet):
    m=bytearray([UNK]*256)
    for i,c in enumerate(alphabet.encode()):m[c]=i
    return bytes(x.translate(m))
def compress(samples):
    sig=set()
    tr,ev=samples
    for key in sorted(tr):
        a,b=tr[key],ev.get(key,b'')
        if len(a)<504 or len(b)<404:continue
        alphabet=bytes(c for c in dict.fromkeys(a+b) if c!=UNK)
        if not (11<=len(alphabet)<=22):continue
        if len(set(a)-{UNK})<11:continue
        abc=alphabet.decode('ascii')
        na=windows(a);nb=windows(b)
        if na<500 or nb<400:continue
        left=translate(a,abc);right=translate(b,abc)
        h=hashlib.sha256(left+b'\xfe'+right).digest()
        if h in sig:continue
        sig.add(h)
        yield key,abc,left,right,na,nb
def prepare(name):
    start=time.monotonic()
    samples=[all_channels(name,part) for part in (0,1)]
    rec=[];seqfile=B/f'work/{name}.bin'
    with seqfile.with_suffix('.tmp').open('wb') as f:
        for i,(rule,abc,left,right,na,nb) in enumerate(compress(samples)):
            seed=int.from_bytes(hashlib.sha256(f'{name}:{rule}'.encode()).digest()[:4],'little')
            rec.append([i,rule,abc,seed,f.tell(),len(left),len(right),na,nb])
            f.write(left);f.write(right)
    seqfile.with_suffix('.tmp').replace(seqfile)
    tsv(B/f'out/{name}_channels.tsv','id extraction alphabet seed byte train_size valid_size train5 valid5',rec)
    print(name,'channels',len(rec),'bytes',seqfile.stat().st_size,'seconds',round(time.monotonic()-start,1),flush=True)
def load(name,ids=None):
    table=read_tsv(B/f'out/{name}_channels.tsv')
    with (B/f'work/{name}.bin').open('rb') as f:
        for a in table:
            i=int(a['id'])
            if ids is not None and i not in ids:continue
            f.seek(int(a['byte']))
            yield i,int(a['seed']),len(a['alphabet']),f.read(int(a['train_size'])),f.read(int(a['valid_size']))
if __name__=='__main__':
    for name in sys.argv[1:]:prepare(name)
