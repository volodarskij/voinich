"""One independently keyed book per draw, with disjoint ranges for splitting."""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import random, re, string, unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TRAIN = ('english','german','french','italian')
CLASSES = ('mono','homo','chunk','copy','local')
AZ = string.ascii_lowercase
N = 16*12*8


@lru_cache(None)
def source(lang, split):
    text = (ROOT / 'data/ref' / (lang + '.txt')).read_text().casefold()
    text = ''.join(c for c in unicodedata.normalize('NFKD', text) if not unicodedata.combining(c))
    words = re.findall('[a-z]+', text)
    cuts = [int(len(words)*f) for f in (.055,.625,.755,.89)]
    if split == 3:
        assert lang == 'spanish'
        return words[cuts[0]:cuts[3]]
    return words[cuts[split]:cuts[split+1]]


def variants(rng, seq, key):
    """Single sign aliases (fold rare letters first) or a prefix code."""
    alphabet = Counter(''.join(seq)).most_common()
    single = rng.random() < .5
    k = rng.randint(2,7)
    if single:
        kept = [c for c,n in alphabet[:26-k]]
        folded = {c:rng.choice(kept) for c,n in alphabet[26-k:]}
        collapse = str.maketrans(folded)
        seq = [w.translate(collapse) for w in seq]
        table = {c:[a] for c,a in zip(kept,key)}
        for c, a in zip(rng.sample(kept[:13],k),key[len(kept):]):
            table[c].append(a)
    else:
        letters = [c for c,n in alphabet]
        variants = rng.sample(letters[:16],rng.randint(3,14))
        n1 = rng.randint(0,20)
        pool = [a+b for a in key[n1:] for b in key]
        rng.shuffle(pool)
        codes = list(key[:n1])+pool
        table = {c:[a] for c,a in zip(letters,codes)}
        for c, a in zip(variants,codes[len(letters):]):
            table[c].append(a)
    mix = rng.uniform(.16,.84)
    out = [''.join(table[c][int(len(table[c])>1 and rng.random()<mix)] for c in w)
           for w in seq]
    pairs = [sorted(v) for v in table.values() if len(v)>1] if single else []
    return out, 'aliases' if single else 'variable', pairs


def blocks(rng, seq, key):
    style = rng.randrange(3)
    vowel = re.compile('[^aeiouy]*[aeiouy]+|[^aeiouy]+')
    width = rng.choice([2,2,3])
    def split(w):
        if style == 0:
            return vowel.findall(w)
        if style == 1:
            return [w[j:j+width] for j in range(0,len(w),width)]
        return re.findall('..|.',w[::-1])
    div = {w:split(w) for w in sorted(set(seq))}
    ranks = Counter(t for w in seq for t in div[w]).most_common()
    # Relax a uniform block length via a prefix-free table.
    n1 = rng.choice([0,5,12,16])
    pool2 = [a+b for a in key[n1:] for b in key]
    rng.shuffle(pool2)
    n2 = rng.randint(60,len(pool2)-90)
    pool3 = [a+b for a in pool2[n2:] for b in key]
    rng.shuffle(pool3)
    codes = list(key[:n1]) + pool2[:n2] + pool3
    table = {b:k for (b,_),k in zip(ranks,codes)}
    code = {w:''.join(table[b] for b in v) for w,v in div.items()}
    return [code[w] for w in seq], 'block'+str(style), []


def edit(rng, w, chars):
    j = rng.randrange(len(w))
    action = rng.randrange(3)
    if action==0 and len(w)>1:
        return w[:j]+w[j+1:]
    return w[:j]+rng.choice(chars)+w[j+(action!=1):]


def copying(rng, seq):
    mode = rng.randrange(3)
    chars = ''.join(seq)
    p = rng.uniform(.26,.9)
    q = rng.uniform(.35,.96)
    out = []
    for i,w in enumerate(seq):
        if i >= 16 and rng.random()<p:
            step = rng.choice((rng.randint(1,14),rng.choice((7,8,9,16)),rng.randint(1,96))[mode:mode+1])
            w = out[i-min(step,i)]
            if rng.random()<q:
                w = edit(rng,w,chars)
                if rng.random()<.22:
                    w = edit(rng,w,chars)
        else:
            w = rng.choice(seq)
        out.append(w)
    return out,'copy'+str(mode),[]


def local(rng, seq):
    mode = rng.randrange(6)
    if mode <= 2:
        if mode==0:
            rng.shuffle(seq)
        elif mode==1:
            seq = rng.choices(seq,k=N)
        else:
            seq = sum((rng.sample(seq[i:i+96],96) for i in range(0,N,96)), [])
        return seq,'reorder'+str(mode),[]
    n = mode-2
    table = defaultdict(list)
    for w in seq:
        v = '^'*n+w+'$'
        for i in range(n,len(v)):
            table[v[i-n:i]].append(v[i])
    out=[]
    for _ in seq:
        w='^'*n
        for j in range(22):
            c = rng.choice(table[w[-n:]])
            if c=='$':
                break
            w+=c
        out.append(w[n:])
    return out,'markov'+str(n),[]


def book(lang, split, label, seed):
    rng = random.Random(seed)
    corpus = source(lang,split)
    start = rng.randrange(len(corpus)-N+1)
    words = corpus[start:start+N]
    key = ''.join(rng.sample(AZ,26))
    if label=='homo':
        return variants(rng,words,key)
    if label=='chunk':
        return blocks(rng,words,key)
    if label=='local':
        words, mode, pairs = local(rng,words)
    elif label=='copy':
        words, mode, pairs = copying(rng,words)
    else:
        assert label=='mono'
        mode, pairs = label,[]
    code = str.maketrans(AZ,key)
    return [w.translate(code) for w in words], mode,pairs


if __name__=='__main__':
    for lang in TRAIN+('spanish',):
        print(lang,[len(source(lang,s)) for s in ((3,) if lang=='spanish' else range(3))])
    for j,c in enumerate(CLASSES):
        unique=[];near=[]
        for i in range(16):
            w,_,_=book(TRAIN[i%4],0,c,1100+j*30+i)
            unique.append(len(set(w)))
            near.append(sum(a==b for a,b in zip(w,w[8:])))
        print(c,sum(unique)/16,sum(near)/16)
