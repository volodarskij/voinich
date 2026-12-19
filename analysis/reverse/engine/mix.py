"""Fit competing programs for writing a whole word. All probability distributions are normalized."""
from collections import Counter,defaultdict
from functools import lru_cache
import random,math,sys,itertools,json
from pathlib import Path
import numpy as np
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME.parent))
from corpus import pages,FOLDS,layout,actual,ABC,write,save,read_book
CHARS=ABC+'$'
CHANNELS=('spell','dict','role_dict','after_end','after_word','local_letters','archive','repeat','recent','edit_last','edit_recent')
SETS={'letters':[0],'lex':list(range(5)),'page':list(range(7)),
      'copy':[0,1,2,3,4,7,8,9,10],'full':list(range(11))}
ROLES=['inside','heading','first','last']

def role(line,i):
    if i==0:return 1 if line['head'] else 2
    return 3 if i==len(line['words'])-1 else 0
def pos(i,n):
    if i==0:return 'start'
    if i==n-1:return 'end'
    return 'middle'
def rule(a,b):
    # Of multiple possible alignments, use the longest common prefix.
    if abs(len(a)-len(b))>1 or a==b:return
    i=0
    while i<min(len(a),len(b)) and a[i]==b[i]:i+=1
    x=int(len(a)>=len(b))
    y=int(len(b)>=len(a))
    if a[i+x:]==b[i+y:]:return pos(i,len(a)+1-x),a[i:i+x],b[i:i+y]

class Alphabet:
    def __init__(self):
        self.ct=defaultdict(Counter)
        self.dist=lru_cache(maxsize=24000)(self.dist)
    @staticmethod
    def keys(g,r,u):
        # u ends just before the symbol being sampled. '^' marks beginning.
        yield ('global',''),2.
        for k in range(1,len(u)+1):
            v=u[-k:]
            yield ('global',v),12.
            yield (g,v),22.
            if k<=3:yield (g,r,v),45.
    def train(self,g,r,w):
        for i,c in enumerate(w+'$'):
            u=('^'+w[:i])[-4:]
            for key,_ in self.keys(g,r,u):
                self.ct[key][c]+=1
    def dist(self,g,r,u):
        allow=CHARS if u!='^' else ABC
        p=[1/len(allow)]*len(allow)
        for key,z in self.keys(g,r,u):
            freq=self.ct.get(key)
            if freq:
                den=z+sum(freq[c] for c in allow)
                p=[(z*b+freq[c])/den for c,b in zip(allow,p)]
        assert abs(sum(p)-1)<1.e-10
        return tuple(p)
    def score(self,g,r,w,h):
        prob=adapt=1.
        for i,c in enumerate(w+'$'):
            u=('^'+w[:i])[-4:]
            p=self.dist(g,r,u)[CHARS.index(c)]
            prob*=p
            x=h.letter.get(u[-2:])
            adapt*=p if x is None else (12*p+x[c])/(12+sum(x.values()))
        return prob,adapt
    def draw(self,g,r,rng,h=None):
        w=''
        while True:
            u=('^'+w)[-4:]
            p=self.dist(g,r,u)
            x=h.letter.get(u[-2:]) if h else None
            if x:
                p=[12*b+x[k] for k,b in zip(CHARS,p)]
            c=rng.choices(CHARS[:len(p)],weights=p,k=1)[0]
            if c=='$':return w
            w+=c
            assert len(w)<512,'degenerate loop'

class History:
    def __init__(self):
        self.all=[]
        self.prior=[]
        self.ct=Counter()
        self.letter=defaultdict(Counter)
    def update(self,w):
        if not w:
            self.prior=[]
            return
        self.all.append(w)
        self.ct[w]+=1
        self.prior=(self.prior+[w])[-8:]
        for j,c in enumerate(w+'$'):
            self.letter[('^'+w[:j])[-2:]][c]+=1

class Machine:
    def __init__(self,train):
        self.spell=Alphabet()
        self.lex=defaultdict(list)
        self.pairs=Counter()
        for p in train:
            g=p['lang']
            h=History()
            for row in p['lines']:
                for i,w in enumerate(row['words']):
                    if w:
                        r=role(row,i)
                        self.spell.train(g,r,w)
                        for k in self.keys(g,r,h,i):self.lex[k].append(w)
                        for a in h.prior:
                            op=rule(a,w)
                            if op:self.pairs[op]+=1
                    h.update(w)
        self.prop={key:{w:n/len(values) for w,n in Counter(values).items()} for key,values in self.lex.items()}
        self.actions=defaultdict(list)
        for (z,x,y),n in self.pairs.items():
            self.actions[z,x].append((y,n))
        self.variants=lru_cache(maxsize=5000)(self.variants)
    @staticmethod
    def keys(g,r,h,i):
        yield (g,)
        yield (g,r)
        if i and h.prior:
            a=h.prior[-1]
            yield (g,'end',a[-1])
            yield (g,'last',a)
    def variants(self,a):
        values=Counter()
        for size in (0,1):
            n=len(a)+1-size
            for i in range(n):
                for b,f in self.actions.get((pos(i,n),a[i:i+size]),()):
                    v=a[:i]+b+a[i+size:]
                    if v:values[v]+=f
        norm=sum(values.values())
        return {k:v/norm for k,v in values.items()}
    def score(self,g,r,h,i,w):
        spell,local=self.spell.score(g,r,w,h)
        out=[spell]*len(CHANNELS)
        for j,key in enumerate(self.keys(g,r,h,i),1):
            lex=self.prop.get(key)
            if lex:out[j]=lex.get(w,0.)
        out[5]=local
        if h.all:out[6]=h.ct[w]/len(h.all)
        if h.prior:
            out[7]=float(w==h.prior[-1])
            out[8]=h.prior.count(w)/len(h.prior)
            edits=[d.get(w,0.) if (d:=self.variants(a)) else spell for a in h.prior]
            out[9]=edits[-1]
            out[10]=sum(edits)/len(edits)
        return out
    def draw(self,g,r,h,i,z,rng):
        if z in (1,2,3,4):
            keys=list(self.keys(g,r,h,i))
            if z<=len(keys) and (src:=self.lex.get(keys[z-1])):
                return rng.choice(src),z,''
        elif z==5:return self.spell.draw(g,r,rng,h),z,''
        elif z==6 and h.all:return rng.choice(h.all),z,''
        elif h.prior and z>=7:
            a=h.prior[-1] if z in (7,9) else rng.choice(h.prior)
            if z in (7,8):return a,z,a
            d=self.variants(a)
            if d:return rng.choices(list(d),weights=list(d.values()))[0],z,a
        return self.spell.draw(g,r,rng),0,''
    def evidence(self,ps):
        rows=[]
        for p in ps:
            h=History()
            for row in p['lines']:
                for i,w in enumerate(row['words']):
                    if w:
                        r=role(row,i)
                        rows.append((p['q'],row['id']+'.w'+str(i+1),r,w,self.score(p['lang'],r,h,i,w)))
                    h.update(w)
        return rows
    def draw_pages(self,ps,mix,seed,trace=None):
        rng=random.Random(seed)
        book={}
        for p in ps:
            h=History()
            grid=[]
            for row in p['lines']:
                line=[]
                for i,mask in enumerate(row['words']):
                    if not mask:w=''
                    else:
                        assert mask=='*'
                        r=role(row,i)
                        z=rng.choices(range(len(CHANNELS)),weights=mix[r])[0]
                        w,k,src=self.draw(p['lang'],r,h,i,z,rng)
                        if trace is not None:
                            trace.append(dict(id=row['id']+'.w'+str(i+1),word=w,chosen=CHANNELS[z],used=CHANNELS[k],source=src))
                    line.append(w)
                    h.update(w)
                grid.append(line)
            book[p['id']]=grid
        return book
    def clear(self):
        self.spell.dist.cache_clear()
        self.variants.cache_clear()

def em(x,prior):
    theta=prior/prior.sum()
    for _ in range(100):
        p=x*theta
        mass=(p/p.sum(1,keepdims=True)).sum(0)+prior
        t=mass/mass.sum()
        if np.max(abs(t-theta))<1e-8:break
        theta=t
    return theta

def fit(data,idx):
    x=np.array([r[-1] for r in data])[:,idx]
    role_id=np.array([r[2] for r in data])
    pooled=em(x,np.ones(len(idx))*.25)
    result=np.zeros((len(ROLES),len(CHANNELS)))
    for r in range(len(ROLES)):
        result[r,idx]=em(x[role_id==r],pooled*100.)
    return result
def select(ps,exclude):
    return [p for p in ps if p['q'] not in exclude]
def part(ps,idx):
    return [p for p in ps if p['q'] in FOLDS[idx]]
def random_seed(ed,f,s,m):
    return 723401+100000*(ed=='IT')+1000*list(SETS).index(m)+10*s+f

def build(ed):
    import time,gc
    start=time.monotonic()
    out=HOME/ed
    out.mkdir(exist_ok=True)
    ps=pages(ed)
    nested={}
    for f,b in itertools.combinations(range(4),2):
        train=select(ps,FOLDS[f]+FOLDS[b])
        machine=Machine(train)
        nested[f,b]=machine.evidence(part(ps,b))
        nested[b,f]=machine.evidence(part(ps,f))
        machine.clear()
        del machine
        gc.collect()
        print(ed,'inner',f,b,round(time.monotonic()-start,1),flush=True)
    weights=[]
    loss=[]
    details=[]
    ops=[]
    books={(name,s):{} for name in SETS for s in range(6)}
    traces=[]
    for f in range(4):
        train=select(ps,FOLDS[f])
        test=part(ps,f)
        masks=layout(test)
        machine=Machine(train)
        inner=[r for b in range(4) if b!=f for r in nested[f,b]]
        assert set(r[0] for r in inner)==set(p['q'] for p in train)
        score=machine.evidence(test)
        x=np.array([r[-1] for r in score])
        roles=np.array([r[2] for r in score])
        q=np.array([r[0] for r in score])
        batch=[dict(q=r[0],id=r[1],role=ROLES[r[2]],real=r[3]) for r in score]
        for (z,a,b),n in machine.pairs.most_common():
            ops.append(dict(fold=f,position=z,before=a,after=b,count=n))
        for name,ids in SETS.items():
            mix=fit(inner,ids)
            for r,t in enumerate(mix):
                assert math.isclose(sum(t),1)
                weights.append(dict(fold=f,model=name,role=ROLES[r],**dict(zip(CHANNELS,t))))
            dist=x*mix[roles]
            prob=dist.sum(1)
            assert np.all((prob>0)&(prob<=1+1e-12))
            for j,p in enumerate(prob):
                batch[j][name]=p
                if name=='full':
                    batch[j]['largest']=CHANNELS[dist[j].argmax()]
                    batch[j]['share']=round(dist[j].max()/p,6)
            for key in sorted(set(q)):
                values=-np.log2(prob[q==key])
                loss.append(dict(ed=ed,model=name,q=key,n=len(values),bits=float(values.sum())))
            for s in range(6):
                trace=traces if name=='full' and s==0 else None
                books[name,s].update(machine.draw_pages(masks,mix.tolist(),random_seed(ed,f,s,name),trace))
        details.extend(batch)
        print(ed,'outer',f,round(time.monotonic()-start,1),flush=True)
        machine.clear()
        del machine
        gc.collect()
    for key,rows in [('weights',weights),('loss',loss),('forecasts',details),('edits',ops),('trace',traces)]:
        write(out/(key+'.tsv'),rows)
    for (m,s),book in books.items():save(ed,m,s,book)
    print(ed,'done',round(time.monotonic()-start,1))
if __name__=='__main__':build(sys.argv[1])
