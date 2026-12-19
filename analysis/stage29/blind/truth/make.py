"""Private generator. Python 3, stdlib. No public metadata."""
import collections as co, hashlib, json, math, random, re
from pathlib import Path
BASE = Path(__file__).resolve().parent
RAW = BASE.parents[3]/'data'/'ZL3b-n.txt'
OUT = BASE.parent/'public'
SEED = 709831465102
TEXTS = ['READ THE LAST WORD ON EVERY PAGE','PLANT THE SEEDS BEFORE THE RAINS',
         'CARRY THE LAMP TO THE NORTH GATE','WHEN THE BELL RINGS OPEN THE BOX',
         'THE FIRST STAR RISES IN THE EAST','KEEP THESE PAGES AWAY FROM WATER',
         'THE ROAD IS CLEAR AFTER THE RAIN','BURN THIS LETTER BEFORE YOU SAIL',
         'THE RED THREAD MARKS THE PASSAGE','THE OLD WELL LIES BEYOND THE OAK',
         'HIDE THIS MAP IN THE HOLLOW TREE','MEET ME WHERE THE TWO ROADS JOIN']
HEAD = 'cosqdyatkl'
TAIL = 'ynrl'
# Ordered, one-based column numbers in these instructions.
OPS = [
 ('fixed','A',dict(j=8,edge=-1,letter='y',inv=0)),
 ('fixed','B',dict(j=3,edge=0,letter='q',inv=1)),
 ('twin','A',dict(i=3,j=4,inv=0)),
 ('twin','B',dict(i=2,j=7,inv=1)),
 ('rank','A',dict(i=1,j=8,inv=0)),
 ('rank','B',dict(i=4,j=6,inv=1)),
 ('above','A',dict(i=5,j=5,inv=0)),
 ('above','B',dict(i=6,j=3,inv=1)),
 ('hinge','A',dict(i=5,j=6,inv=0,table='cqdo')),
 ('hinge','B',dict(i=2,j=3,inv=1,table='ocqs')),
 ('walk','A',dict(route=[1,2,3,4,5,6,7,8],inv=0)),
 ('walk','B',dict(route=[5,2,8,4,1,7,3,6],inv=1))]
def source():
    grp = '-'
    C = dict(A=co.Counter(),B=co.Counter())
    for line in RAW.read_text().splitlines():
        if re.match(r'^<[^>.]+>',line):
            m=re.search(r'\$L=(.)',line)
            grp=m[1] if m else '-'
        if grp in C and re.match(r'^<[^>]+,.P0>',line):
            for w in re.split(r'[.,]',re.sub(r'<[^>]+>', '',line).strip()):
                if re.fullmatch('[a-z]{3,10}',w) and w[0] in HEAD and w[-1] in TAIL:
                    C[grp][w]+=1
    return C
def decks(count):
    common = [w for w,_ in count.most_common()]
    cards = []
    for h in HEAD:
        for t in TAIL:
            cards.extend([w for w in common if w.startswith(h) and w.endswith(t)][:6])
    twin = [w for w in cards if w.startswith(('ch','sh')) and switch(w) in cards]
    return cards,twin
def switch(w):
    return ('s' if w[0]=='c' else 'c') + w[1:]
def draw(rng,pool,count,prefix,prev):
    # Urn weights correspond to units, doubletons, etc. in a short list.
    favored = {'n':'cs','y':'oq','r':'dy','l':'cs'}.get(prefix[-1][-1] if prefix else '', '')
    if prefix and rng.randrange(8)==0 and prefix[-1] in pool:
        return prefix[-1]
    if prev and rng.randrange(8)==0 and prev[len(prefix)] in pool:
        return prev[len(prefix)]
    return rng.choices(pool,[math.isqrt(count[w])*(4 if w[0] in favored else 1) for w in pool])[0]
def propose(op,p,x,n,line,prev,cards,twin):
    k=len(line)+1
    j=p['route'][n%8] if op=='walk' else p['j']
    if op=='twin' and k==p['i']:
        return twin
    if k!=j:
        return cards
    if op=='fixed':
        return [w for w in cards if (w[p['edge']]==p['letter'])==x]
    if op=='twin':
        a=line[p['i']-1]
        return [switch(a) if x else a]
    if op=='rank':
        a=line[p['i']-1]
        return [w for w in cards if len(w)!=len(a) and (len(w)>len(a))==x]
    if op=='above':
        t = prev[p['i']-1][-1] if prev else 'y'
        return [w for w in cards if (w[-1]==t)==x]
    if op=='hinge':
        h=p['table'][TAIL.index(line[p['i']-1][-1])]
        return [w for w in cards if (w[0]==h)==x]
    if op=='walk':
        return [w for w in cards if (w[-1]=='y')==x]
    raise ValueError(op)
def generate(rng,op,group,p,msg,count):
    cards,twin=decks(count)
    if msg is not None:
        assert re.fullmatch('[A-Z ]{32}',msg)
        bits=''.join(format(ord(c),'08b') for c in msg)
    rows=[]
    for n in range(256):
        # Matched controls: eight-phase copyist cadence, with no text input.
        b = int(bits[n]) if msg else int(rng.randrange(8)<(1,6,2,3,4,4,3,4)[n%8])
        x = b ^ p['inv']
        line=[]
        prev=rows[-1] if rows else []
        while len(line)<8:
            pool=propose(op,p,x,n,line,prev,cards,twin)
            if not pool: # rank cannot go shorter than 3 or longer than maximum
                assert op=='rank'
                line=[]
                continue
            line.append(draw(rng,pool,count,line,prev))
        rows.append(line)
    return ''.join(' '.join(row)+'\n' for row in rows).encode('ascii')
def create_or_compare(path,buf):
    if path.exists():
        if path.read_bytes()!=buf:
            raise RuntimeError(f"Different content at {path}, refusing to overwrite")
    else:
        path.write_bytes(buf)
def main():
    source_counts=source()
    rng=random.Random(SEED)
    messages=TEXTS.copy()
    rng.shuffle(messages)
    jobs=[(op,g,p,msg) for (op,g,p),m in zip(OPS,messages) for msg in (m,None)]
    rng.shuffle(jobs)
    keys={}
    h=hashlib.sha256()
    for i,(op,g,p,msg) in enumerate(jobs,1):
        name=f'{i:02}.txt'
        seed=rng.getrandbits(64)
        buf=generate(random.Random(seed),op,g,p,msg,source_counts[g])
        keys[name]=dict(op=op,group=g,params=p,message=msg,seed=seed,sha256=hashlib.sha256(buf).hexdigest())
        create_or_compare(OUT/name,buf)
        h.update(buf)
    record=dict(seed=SEED,source=hashlib.sha256(RAW.read_bytes()).hexdigest(),sha256=h.hexdigest(),keys=keys)
    create_or_compare(BASE/'keys.json',(json.dumps(record,indent=2)+'\n').encode())
    print(h.hexdigest())
if __name__=='__main__': main()
