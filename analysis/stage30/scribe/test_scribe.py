"""Reproduce the tests in plan.md with Python 3, standard library only."""
import sys, re, csv, itertools, json, math, hashlib
from pathlib import Path
from collections import Counter, defaultdict
from statistics import mean
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import iv

def geometry():
    with open(HERE.parent / 'geometry.tsv') as f:
        return {row['locus']: tuple(int(row[k]) for k in ('x0','y0','x1','y1'))
                for row in csv.DictReader(f, delimiter='\t')
                if all(row[k] for k in ('x0','y0','x1','y1'))}

G = geometry()
def x(r):
    if r.name not in G: return None
    a,_,b,_ = G[r.name]
    return (a+b)/2
def width(r):
    if r.name not in G: return None
    a,_,b,_ = G[r.name]
    if b>a: return b-a
def expected(r):
    s = re.sub('ch|sh|c[ktpf]h','C','.'.join(r.words))
    effects = {'i':-25,'.':-5,'k':1,'t':1,'f':1,'p':1,'C':24,'m':12,'e':-7}
    return sum(30+effects.get(c,0) for c in s)

def sign(v):
    d = [n for n in v if n is not None]
    pos, neg = sum(n>0 for n in d), sum(n<0 for n in d)
    n = pos + neg
    return {'n':len(d), 'pos':pos, 'neg':neg, 'tie':len(d)-n,
            'avg':mean(d) if d else None,
            'p':sum(math.comb(n,i) for i in range(pos,n+1))/2**n if n else None}

def cluster_p(vals):
    a = list(vals.values())
    if not a: return {}
    k = sum(sum(v*s for v,s in zip(a,signs))>=sum(a)
            for signs in itertools.product((-1,1),repeat=len(a)))
    return {'delta_sum':dict(vals), 'p':k/2**len(a)}

def panels(rows, q):
    rx = {'O':r'f(?:88|89)[rv]', 'S':r'f(?:99|10[012])[rv]'}[q]
    return {p:list(group) for p,group in itertools.groupby(
        (r for r in rows if r.q==q and re.match(rx,r.p)), key=lambda r:r.p)}

def split_physical(group):
    # Exploratory check. Leftward reset by >10% of local x span.
    xx = [x(r) for r in group if x(r) is not None]
    if not xx: return [group]
    threshold = (max(xx)-min(xx))/10
    blocks = [[]]
    last = None
    for r in group:
        z = x(r)
        if z is not None:
            if last is not None and last-z>threshold: blocks.append([])
            last = z
        blocks[-1].append(r)
    return blocks

def pairs(data, require_marker=True, physical=False):
    result = []
    for p,rs in data.items():
        c = None
        for kind,block in itertools.groupby(rs,key=lambda r:r.kind):
            block = list(block)
            if kind=='Lf':
                for j,row in enumerate(split_physical(block) if physical else [block]):
                    if len(row)<2: continue
                    a,b = row[0],row[-1]
                    heading = c if j==0 else None
                    keys = {'p':p, 'C':heading.name if heading else '', 'A':a.name, 'B':b.name,
                            'nLf':len(row), 'C_text':heading.raw if heading else '',
                            'A_text':a.raw, 'B_text':b.raw, 'xA':x(a), 'xB':x(b),
                            'widthA':width(a), 'widthB':width(b)}
                    result.append(keys)
                    if require_marker and any(r.marker!='@' for r in (a,b)):
                        keys['skip']='marker'
                        continue
                    if not a.words[0] or not b.words[0]:
                        keys['skip']='unclear'
                        continue
                    keys['T'] = len(b.words[0])-len(a.words[0])
                    keys['Lc_before'] = heading is not None
                    if heading and heading.words[0]:
                        keys['H'] = len(heading.words[0])-len(a.words[0])
                        # Exploratory decomposition of the role effect.
                        lens = [len(r.words[0]) for r in row if r.words[0]]
                        keys['Lc_minus_meanLf'] = len(heading.words[0])-mean(lens)
                        keys['otherLf_minus_firstLf'] = mean(lens[1:])-lens[0]
                    if not all(a.words+b.words):continue
                    na,nb = sum(map(len,a.words)),sum(map(len,b.words))
                    keys['T_all'] = nb-na
                    keys['single'] = len(a.words)==len(b.words)==1
                    if not (width(a) and width(b)):continue
                    keys['D'] = expected(b)/width(b)-expected(a)/width(a)
                    keys['W_A'],keys['W_B'] = expected(a),expected(b)
                    keys['width_change'] = width(b)-width(a)
                    keys['per_EVA_reduction'] = width(a)/na-width(b)/nb
                    keys['x_change'] = x(b)-x(a)
            c = block[0] if kind=='Lc' else None
    return result

def summarize(pairs):
    out = {k:sign(row.get(k) for row in pairs)
           for k in ('T','T_all','H','D','x_change','width_change','per_EVA_reduction')}
    out['rows'] = len(pairs)
    for col in ('Lc_minus_meanLf','otherLf_minus_firstLf'):
        out['explore_'+col] = sign(z.get(col) for z in pairs)
    out['explore_D_omit'] = {p:sign(z.get('D') for z in pairs if z['p']!=p)
                             for p in sorted(set(z['p'] for z in pairs if 'D' in z))}
    for col in ['D','T']:
        out[col+'_single'] = sign(z.get(col) for z in pairs if z.get('single'))
        out[col+'_afterLc'] = sign(z.get(col) for z in pairs if z.get('Lc_before'))
    out['D_equal'] = sign(z.get('D') for z in pairs if z.get('T_all')==0)
    out['D_equal_first'] = sign(z.get('D') for z in pairs if z.get('T')==0)
    panels,folios = Counter(), Counter()
    for z in pairs:
        if 'T' in z:
            panels[z['p']] += z['T']
            folios[re.match('f[0-9]+',z['p']).group()] += z['T']
    out['panels'] = cluster_p(panels)
    out['folios'] = cluster_p(folios)
    return out

def textset(block, minlen, allow_pair):
    words = set()
    for r in block:
        words.update(w for w in r.words if len(w)>=minlen)
        if allow_pair:
            words.update(u+v for u,sep,v in zip(r.words,r.cuts,r.words[1:])
                         if u and v and sep in ('.',',') and len(u+v)>=minlen)
    return words

def adjacent(data, which=None, minlen=4, allow_pair=False):
    dist, obs = Counter({0:1}), 0
    details = []
    nloc = 0
    for p,rs in data.items():
        blocks = [(k,list(g)) for k,g in
                  itertools.groupby(rs,key=lambda r:'L' if r.kind in ('Lc','Lf') else r.kind)]
        valid = [(a,b) for (k,a),(l,b) in zip(blocks,blocks[1:]) if (k,l)==('L','P0')]
        if len(valid)<2: continue
        sets = [textset(b,minlen,allow_pair) for a,b in valid]
        matrix = []
        hits = []
        for i,(labels,_) in enumerate(valid):
            vocab = {r.name:{w for w in r.words if len(w)>=minlen}
                     for r in labels if which is None or which==r.kind}
            nloc += sum(bool(words) for words in vocab.values())
            counts = []
            for j,words in enumerate(sets):
                both = {name:sorted(v&words) for name,v in vocab.items() if v&words}
                if both: hits.append({'label_block':i+1,'text_block':j+1,'matches':both})
                counts.append(len(both))
            matrix.append(counts)
        local = Counter(sum(matrix[i][j] for i,j in enumerate(perm))
                        for perm in itertools.permutations(range(len(valid))))
        new = Counter()
        for a,m in dist.items():
            for b,n in local.items():new[a+b]+=m*n
        dist = new
        obs += sum(row[i] for i,row in enumerate(matrix))
        details.append({'p':p,'blocks':[(a[0].name,b[0].name) for a,b in valid],
                        'matrix':matrix,'hits':hits})
    total = sum(dist.values())
    return {'n_eligible':nloc,'observed':obs,'expected':sum(k*v for k,v in dist.items())/total,
            'p':sum(v for k,v in dist.items() if k>=obs)/total,
            'permutations':total,'distribution':dict(sorted(dist.items())),'details':details}

def run():
    digest = hashlib.sha256((HERE/'plan.md').read_bytes()).hexdigest()
    assert digest==(HERE/'plan.sha256').read_text().split()[0]
    results = {}
    raw = []
    for book in ('ZL','IT'):
        for join in (True,False):
            rows = iv.read(book,join=join)
            for q in ('O','S'):
                key = f"{q}_{book}_" + ('join' if join else 'split')
                data = panels(rows,q)
                runs = pairs(data)
                raw.extend(dict(sample=key,**r) for r in runs)
                stats = summarize(runs)
                stats['any_marker'] = summarize(pairs(data,False))['T']
                stats['explore_reset'] = summarize(pairs(data,physical=True))
                stats['exact'] = adjacent(data)
                stats['explore_text_pair'] = adjacent(data,allow_pair=True)
                for k in ('Lc','Lf','any_length'):
                    m = adjacent(data,k) if k!='any_length' else adjacent(data,minlen=1)
                    stats['exact_'+k] = {key:m[key] for key in ('n_eligible','observed','expected','p')}
                results[key] = stats
                print(key, 'T', stats['T'], 'D',stats['D'],'H',stats['H'])
                print('  exact', *(stats['exact'][k] for k in ('n_eligible','observed','expected','p')))
    (HERE/'results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
    with (HERE/'pairs.tsv').open('w') as f:
        writer = csv.DictWriter(f, list(dict.fromkeys(k for r in raw for k in r)),
                                delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(raw)

if __name__=='__main__':
    run()
