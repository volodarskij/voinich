"""Prepare synthetic panels and locked indices. The reader sees only puzzles.jsonl."""
from names import *
import secrets,json,hashlib
BANK='mare arbor rosa terra luna sol sidus stella mensis dies annus mare domus manus pars gemma aqua ager ruber aurora tempus geminus ignis longe primo aster mare meridies orbis lumen aries liber'.split()
def pack(s,rng):
    # Representative switches in otherwise alphabetic spellings.
    pieces=[list(t) for t in s];left=Counter(''.join(s))
    budget=rng.randint(4,7)
    for it in range(100):
        p=rng.choice(pieces)
        i=rng.randrange(len(p)-1)
        a,b=p[i:i+2]
        if len(a)+len(b)!=2 or left[a]<2 or left[b]<(3 if b==a else 2):continue
        p[i:i+2]=[a+b];left[a]-=1;left[b]-=1
        budget-=1
        if not budget:break
    return pieces
def emit(seed,n=24,more=False):
    rng=random.Random(seed)
    tar=targets('notes')
    pages=sequences(data('IT'),True,False)
    signals={p:'?'.join(s for a,pos,s in pages[SIG[p]] if a.split('.')[0]==p) for p in SIG}
    alpha=sorted(set(''.join(signals.values()))-{'?'})
    output=sorted(set(''.join(tar)))
    vocabulary=sorted(set(s for s in BANK if set(s)<=set(output) and s not in tar))
    def substitute(a):
        u=sorted(a)
        return dict(zip(u,rng.sample(alpha,len(u))))
    def make(kind):
        base=[q.split() for q in PAGES]
        singles=[p for p in base if len(p)==1];dbl=[p for p in base if len(p)==2]
        rng.shuffle(singles);rng.shuffle(dbl)
        for p in dbl:rng.shuffle(p)
        layout=[(singles if len(q.split())==1 else dbl).pop() for q in PAGES]
        # All original messages use only parts present in the training letters.
        phrases=rng.sample(vocabulary,5)
        parts=pack(tar,rng) if kind in ('variable','shuffle','local') else [list(s) for s in tar]
        abbreviations=sorted({w for row in parts for w in row})
        assert set(output)<=set(abbreviations)
        crypt=substitute(abbreviations)
        other=substitute(abbreviations)
        def enc(row,k):return ''.join((other if kind=='alternate' and i%2 else k)[c] for i,c in enumerate(row))
        codes=[enc(row,substitute(abbreviations) if kind=='local' else crypt) for row in parts]
        aliases={}
        if kind=='aliases':
            spare=sorted(set(alpha)-set(crypt.values()))
            repeats=[c for c in output if ''.join(tar).count(c)>1]
            letters=rng.sample(repeats,6)
            aliases=dict(zip(letters,rng.sample(spare,len(letters))))
            for c,code in aliases.items():
                points=[(i,j) for i,t in enumerate(tar) for j,ch in enumerate(t) if ch==c]
                for i,j in rng.sample(points,max(1,len(points)//2)):
                    codes[i]=codes[i][:j]+code+codes[i][j+1:]
        if kind=='shuffle':
            idx=list(range(10))
            while any(i==j for i,j in enumerate(idx)):rng.shuffle(idx)
            codes=[codes[i] for i in idx]
        if kind in ('local','shuffle'):crypt=substitute(abbreviations)
        words=[enc(s,crypt) for s in phrases]
        if aliases:
            words=[''.join(aliases[c] if c in aliases and rng.random()<.5 else crypt[c] for c in w) for w in phrases]
        def implant(bg,u):
            pos=rng.choice([j for j in range(len(bg)-len(u)+1) if '?' not in bg[j:j+len(u)]])
            return bg[:pos]+u+bg[pos+len(u):]
        inputs=[[implant(signals[p],c) for p in lst] for c,lst in zip(codes,layout)]
        public=dict(train=[v[0] for v in inputs],test=[v[1] for v in inputs if len(v)>1],mystery=' '.join(words))
        private=dict(kind=kind,ordered=layout,inserted=codes,plain=' '.join(phrases),mapping={c:w for w,c in crypt.items()},switch={c:w for w,c in other.items()} if kind=='alternate' else {})
        if aliases:private["mapping"].update({v:c for c,v in aliases.items()})
        return public,private
    trials=[make(kind) for kind in ['direct','variable','alternate','shuffle','local']+(['aliases'] if more else []) for j in range(n)]
    rng.shuffle(trials)
    prompts=[];truth=[]
    for j,(x,y) in enumerate(trials):
        x['id']=y['id']='T%03d'%(j+1)
        prompts.append(json.dumps(x,sort_keys=True))
        truth.append(json.dumps(y,sort_keys=True))
    return [('puzzles.jsonl','\n'.join(prompts)+'\n'),('truth.jsonl','\n'.join(truth)+'\n')]
def make(more=False):
    d=B/('challenge2' if more else 'challenge');d.mkdir(exist_ok=True)
    if (d/'seed.txt').is_file():seed=int((d/'seed.txt').read_text())
    else:
        seed=secrets.randbits(96)
        (d/'seed.txt').write_text(str(seed)+'\n')
    for f,s in emit(seed,more=more):(d/f).write_text(s)
    (d/'inputs.sha256').write_text(''.join(hashlib.sha256((d/f).read_bytes()).hexdigest()+'  '+f+'\n' for f in ['puzzles.jsonl','truth.jsonl','seed.txt']))
if __name__=='__main__':make()
