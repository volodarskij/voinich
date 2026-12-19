"""A second exploratory pass on the first 20 bytes. Carry pairs across lines."""
from core import *
from additional import lateral

def lag_feats(rows,abc):
    mask=(1<<(8*TRAIN))-1
    # First bit is always 0, as set by the task, when no previous row exists.
    def variants(name,b):
        yield name,b
        yield '!'+name,mask^b^1
    for name,b in lateral(rows):
        yield from variants(name,b)
    for lag in (1,2,3,4,8):
        for i,col in enumerate(zip(*rows)):
            words=list(col)
            pairs=list(zip(words,words[lag:]))
            for lab,fn in [('len',len),('lex',str),('initial',lambda w:w[0]),('final',lambda w:w[-1]),('first2',lambda w:w[:2]),('last2',lambda w:w[-2:]),('parity',lambda w:len(w)%2),('q',lambda w:'q' in w),('y',lambda w:w[-1]=='y')]:
                vals=[(fn(a),fn(b))for a,b in pairs]
                for op,pred in (('=',lambda u,v:u==v),('>',lambda u,v:u>v),('<',lambda u,v:u<v)):
                    yield from variants(f'lag{lag}[{i}]{op}now[{i}].{lab}',pack([False]*lag+[pred(a,b) for a,b in vals]))
    for name,b in features(rows,abc):
        if name.startswith(('n','len(','ord(', 'sumlen','lex(')) and (name.endswith('%2') or '>=' in name or 'ord(' in name):
            yield name,b
            yield 'lag1:'+name,(b<<1)&mask
            yield 'lag1!:'+name,((b<<1)&mask)^1

def report(num,shuffled):
    rows=load(num)
    if shuffled: Random(29000+int(num)).shuffle(rows)
    hits,near,n=search(lag_feats(rows,gram(rows)),TRAIN)
    print(num,shuffled,len(hits),repr(list(hits))[:160],near[:1],flush=True)
    return dict(hits=hits,near=near,classes=n)

if __name__=='__main__':
    data={num:dict(original=report(num,False),shuffled=report(num,True))for num in IDS}
    (BASE/'lagged.json').write_text(json.dumps(data,indent=2))
