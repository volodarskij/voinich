"""Cross-bifolium check of the two tables in Tetrabiblos I.20-21.

See HISTORICAL.md for the decision rule and sources. Predictions refer to
the hypothetical table assignment, never to an established reading.
"""
from itertools import combinations, product
import re
from common import np, group, read, rows, write, sheet, HERE
from rays import kernel

PLANETS = 'JVHMS'
VARIANTS = ('egypt', 'ptolemy_web', 'ptolemy_M6')
HIST = rows(HERE/'historical.txt')
PANELS = {r['sign']:r['panels'].split(',') for r in HIST if r['panels']!='-'}
ORDER = list(PANELS)
BOOK = group([r for r in read('ZL') if r.kind=='Lz'], lambda r:r.p)
GAP = 'empty'
N = 19999

def parse():
    tables = {}
    for idx, label in enumerate(VARIANTS):
        overall = [0]*5
        data = {}
        for r in HIST:
            series = r[VARIANTS[min(idx,1)]]
            if idx==2 and r['sign']=='Libra':
                assert series.endswith('S6')
                series = series[:-2]+'M6'
            letters = ''.join(c*int(length) for c,length in re.findall(r'([JVHMS])(\d+)',series))
            assert len(letters)==30
            for i,c in enumerate(PLANETS):
                overall[i] += letters.count(c)
            if r['sign'] in PANELS:
                data[r['sign']] = [PLANETS.index(c) for c in letters]
        assert overall==([79,82,76,60,63] if idx==1 else [79,82,76,66,57])
        tables[label] = np.array([data[a] for a in ORDER])
    return tables

def blocks():
    # The unlabelled position has been specified in the earlier image work.
    raster = [r['row'] for r in rows(HERE.parent/'stage38/numbers/ordinal/key.tsv') if r['ring']=='f72r2.7']
    assert raster[12:15]==['f72r2.19',GAP,'f72r2.20']
    out = {}
    for page, data in BOOK.items():
        out[page] = []
        for r in data:
            if r.marker=='@':
                out[page].append([])
            if r.name=='f72r2.20':
                out[page][-1].append(GAP)
            out[page][-1].append(r.name)
    assert raster==out['f72r2'][1]
    return out

SEGMENTS = blocks()
TABLES = parse()

def sequence(sign, block_order=1, direction=1):
    return [address for page in PANELS[sign] for run in SEGMENTS[page][::block_order]
            for address in run[::direction]]

def random_orders(m, n=N, seed=4057):
    orders = np.tile(np.arange(m),(n+1,1))
    orders[1:] = np.random.default_rng(seed).permuted(orders[1:], axis=1)
    return orders

def quantile(values, sought=None):
    if sought is None:
        sought = values[0]
    return float((values>=sought-1.e-10).mean())

def stats(x):
    return [x[0],x[1:].mean(),*np.quantile(x[1:],[.025,.975]),quantile(x)]

class Data:
    def __init__(self,ed='ZL',trim=False):
        self.ed = ed
        self.names = [name for name in ORDER if not trim or name not in ('Leo','Virgo')]
        self.tag = ed+('_8' if trim else '_10')
        self.original = [ORDER.index(name) for name in self.names]
        self.m = m = len(self.names)
        pages = [{sheet(p) for p in PANELS[name]} for name in self.names]
        self.pairs = [(i,j) for i,j in combinations(range(m),2) if pages[i].isdisjoint(pages[j])]
        self.allowed = np.zeros((m,m))
        for i,j in self.pairs:
            self.allowed[i,j] = self.allowed[j,i] = 1
        self.num = self.allowed.sum(1)
        assert np.all(self.num>0)
        self.addr = [a for name in self.names for a in sequence(name)]
        assert len(self.addr)==len(set(self.addr))==30*m
        lookup = {r.name:''.join(r.words) for r in read(ed) if r.kind=='Lz' and all(r.words)}
        self.words = [lookup.get(a,'') for a in self.addr]
        self.center = C = np.zeros((m*30,m*30))
        self.ring = {}
        loc = {a:k for k,a in enumerate(self.addr)}
        for name in self.names:
            for page in PANELS[name]:
                for run in SEGMENTS[page]:
                    self.ring.update({a:run[0] for a in run})
                    idx = [loc[a] for a in run if a in lookup]
                    if len(idx)>1:
                        C[np.ix_(idx,idx)] = np.eye(len(idx))-1/len(idx)
        self.active = np.diag(C)>0
        self.K = self.cosine(kernel(self.words))
        self.orders = random_orders(m)
        self.true = TABLES['egypt'][self.original]
        self.mask = self.allowed.repeat(30,0).repeat(30,1)
        self.denom = 900*len(self.pairs)
        self.rowcount = self.num.repeat(30)
        assert np.allclose(C@C,C)

    def cosine(self,K):
        centered = self.center@K@self.center.T
        return centered.reshape(self.m,30,self.m,30).transpose(0,2,1,3)

    def scores(self,K,y,orders):
        # Precompute scalar agreement for every possible pairing of two
        # physical signs with two external rows. A permutation just indexes it.
        assert y.ndim==2
        board = np.eye(5)[y]
        score = np.zeros(len(orders))
        for i,j in self.pairs:
            per_degree = K[i,j] @ board
            h = board.reshape(len(y),-1) @ per_degree.reshape(len(y),-1).T
            score += h[orders[:,i],orders[:,j]]
        return score/self.denom

    def accuracy(self):
        # Predict from text, or from the position in the sequence alone.
        m = self.m
        K = self.K.transpose(0,2,1,3).reshape(m*30,m*30)*self.mask
        plan = self.true
        # Of the m signs, each has m possible rows. Reuse partial scores.
        board = np.eye(5)[plan]
        c = np.stack([K[:,i*30:(i+1)*30]@board for i in range(m)])
        out = np.empty((len(self.orders),2))
        records = []
        for start in range(0,len(self.orders),256):
            sample = self.orders[start:start+256]
            expected = plan[sample].reshape(len(sample),-1)
            raw = c[np.arange(m)[:,None],sample.T].sum(0)
            raw /= self.rowcount[None,:,None]
            position = (self.allowed @ board[sample].reshape(len(sample),m,-1)).reshape(raw.shape)
            for col,points in enumerate((raw,position)):
                leaders = points>=points.max(-1,keepdims=True)-1e-10
                match = np.take_along_axis(leaders,expected[...,None],-1)[...,0]
                credits = match/leaders.sum(-1)
                out[start:start+len(sample),col] = credits[:,self.active].mean(1)
                if start==0 and col==0:
                    for k,a in enumerate(self.addr):
                        t = self.names[k//30]
                        pred = ''.join(PLANETS[j] for j in np.flatnonzero(leaders[0,k])) if self.active[k] else ''
                        records.append([self.tag,t,k%30+1,a,self.ring[a],self.words[k],int(self.active[k]),
                                        int(self.rowcount[k]),PLANETS[expected[0,k]],pred,
                                        credits[0,k] if self.active[k] else '',*points[0,k]])
                    signal = np.take_along_axis(raw[0],expected[0,:,None],-1)[:,0]
                    check = np.dot(signal,self.rowcount)/(2*self.denom)
        return out,records,check

    def grid(self):
        descriptors = []
        variants = []
        for variant,block_order,direction in product(VARIANTS,(1,-1),(1,-1)):
            for offset in range(30):
                seq = []
                for name in self.names:
                    old = sequence(name)
                    new = sequence(name,block_order,direction)
                    idx = [(new.index(a)+offset)%30 for a in old]
                    seq.append(TABLES[variant][self.original][:,idx])
                variants.append(seq)
                descriptors.append([variant,block_order,direction,offset])
        # dimensions: hypothesis, physical sign, historical row, degree, planet
        z = np.eye(5)[np.array(variants)]
        assert (z[0,0].argmax(2)==self.true).all()
        all_scores = np.zeros((len(descriptors),len(self.orders)))
        for i,j in self.pairs:
            k = self.K[i,j]
            h = (z[:,i].reshape(len(z),self.m,150) @
                 (k @ z[:,j]).reshape(len(z),self.m,150).swapaxes(1,2))
            all_scores += h[:,self.orders[:,i],self.orders[:,j]]
        all_scores /= self.denom
        maximum = all_scores.max(axis=0)
        detail = [[self.tag,*desc,*stats(x),quantile(maximum,x[0])]
                  for desc,x in zip(descriptors,all_scores,strict=True)]
        best = int(all_scores[:,0].argmax())
        return detail,[self.tag,*descriptors[best],*stats(maximum)],all_scores[0]

    def test(self):
        fixed = self.scores(self.K,self.true,self.orders)
        # Column t from row s is the t-th cyclic rotation of that sign's row.
        rotated = np.stack([np.roll(target,-d) for target in self.true for d in range(30)])
        roll = np.random.default_rng(2160).integers(0,30,size=self.orders.shape)
        roll[0,:] = 0
        shifts = self.scores(self.K,rotated,roll+30*np.arange(self.m))
        acc,records,verify = self.accuracy()
        grid,best,first = self.grid()
        assert np.allclose(first,fixed) and np.allclose([shifts[0],verify],fixed[0])
        main = [[self.tag,len(self.pairs),int(self.active.sum()),method,*stats(x)]
                for method,x in zip(('table','shift','hit','position'),(fixed,shifts,acc[:,0],acc[:,1]))]
        return main,records,grid,best

    def power(self):
        rng = np.random.default_rng(16406)
        orders = random_orders(self.m,n=999,seed=723)
        words = [p+w for p in ('ok','ot','ol','or','od') for w in self.words]
        base = kernel(words)
        loc = np.arange(len(self.addr))
        for trial in range(100):
            y = rng.permutation(self.true)
            random_mark = rng.integers(0,5,len(loc))
            fraction = rng.random(len(loc))
            for rate in (1,.5,.25,0):
                group_id = np.where(fraction<rate,y.ravel(),random_mark)
                use = loc+group_id*len(loc)
                K = self.cosine(base[np.ix_(use,use)])
                p = quantile(self.scores(K,y,orders))
                yield [trial,rate,p,int(p<=.01)]

def main():
    results,labels,models,summary = [],[],[],[]
    for surface,trim in (('ZL',False),('IT',False),('ZL',True),('IT',True)):
        data = Data(surface,trim)
        print(data.tag,flush=True)
        a,b,c,d = data.test()
        results.extend(a)
        labels.extend(b)
        models.extend(c)
        summary.append(d)
    f = 'observed null_mean q025 q975 p'
    g = 'sample table order direction offset '+f
    write('hist_test.tsv','sample pairs available method '+f,results)
    write('hist_positions.tsv','sample sign slot id series text active train_signs assumed predicted hit J V H M S',labels)
    write('hist_grid.tsv',g+' p_max',models)
    write('hist_max.tsv',g,summary)
    write('hist_power.tsv','trial probability p detected',Data().power())

if __name__=='__main__':
    main()
