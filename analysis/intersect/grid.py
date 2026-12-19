"""Intersections of attested forms across the four rows. Python 3.11+."""
from roles import *
from itertools import combinations, permutations
import re, json, hashlib
from reading import bank

ROWS=('ok','ot','qok','qot')
D=[k['word'] for k in read('identity.tsv') if k['mode']=='ZL' and k['split']=='bifolio']
E=sorted(set(w[2:] for w in D if w.startswith(ROWS[:2])))
assert len(E)==16
def data(write=False):
    m={r['word']:r for r in read('visual/words.tsv')}
    flags={}
    for c,types in [('P','Lf Lc'),('Z','Lz Ls'),('B','Ln Lt')]:
        flags.update({k:c for k in types.split()})
    vis={}
    for w in [p+e for p in ROWS for e in E]:
        vis[w]=set(flags[k[:2]] for k in m[w]['strict_labels'].split(',') if k[:2] in flags)
    counts={}
    grid=[]
    for mode in ('ZL','IT','ZL+'):
        counts[mode]=Counter(w for *_,w,u,v,r,s in tokens(mode))
    for e in E:
        for p in ROWS:
            w=p+e
            assert counts['ZL'][w]==int(m[w]['P'])
            grid.append(dict(eva=w,row=p,tail=e,**{v:c[w] for v,c in counts.items()},in178=int(w in D),
                labels=m[w]['strict_labels'],classes=''.join(sorted(vis[w])),sections=m[w]['P_sections']))
    contexts=defaultdict(list)
    for q,b,p,l,i,w,u,v,r,s in tokens():
        if w in vis and v in vis:
            contexts[w,v].append((re.match('f[0-9]+|fRos',p)[0],l+':'+str(i)))
    pairs=[]
    for a,b in sorted(contexts):
        add=contexts[a,b];k=len({x[0] for x in add})
        if k>=2:pairs.append(dict(w1=a,w2=b,count=len(add),leaves=k,loc=' '.join(s for _,s in add)))
    if write:
        save('forms.tsv',grid);save('pairs.tsv',pairs)
    return vis,[(q['w1'],q['w2']) for q in pairs]
def books():
    groups=defaultdict(list)
    for cat,name,ws in bank(True): groups[cat].append((name,ws))
    for name in 'english french german spanish finnish portuguese polish swedish'.split():
        s=(HERE.parents[1]/'data/ref'/f'{name}.txt').read_text(encoding='utf8')
        s=s.split('*** START OF THE PROJECT GUTENBERG',1)[1].split('\n',1)[1].split('*** END OF THE PROJECT GUTENBERG')[0]
        groups[name].append((name,re.findall(r'[^\W\d_]+',s.lower())))
    return groups
def topic(n):
    if n in ('pliny_II','isidore_III'):return 'Z'
    if n.startswith('celsus_') or n in ('isidore_IV','isidore_XI','pliny_XXIX','pliny_XXXI','pliny_XXXII'):return 'B'
    if n.startswith(('macer','pliny_')) or n=='isidore_XVII':return 'P'
    return '-'
def catalog(seq):
    wit=defaultdict(set);adj=Counter();total=Counter()
    for name,ws in seq:
        c=topic(name)
        for w in set(ws)-{'#'}:wit[w].add(c)
        total.update(w for w in ws if w!='#')
        adj.update((u,v) for u,v in zip(ws,ws[1:]) if '#' not in (u,v))
    return wit,adj,total
def bases(vocab,step):
    ends=defaultdict(set)
    for v in sorted(vocab):
        z=v[::step]
        for j in range(1,len(z)+1):
            ends[z[:j]].add(z[j:])
    return {k:d for k,d in ends.items() if len(d)>=16}
def joins(d):
    # Every k-clique of rows with 16 shared continuations contains these pairs.
    keys=sorted(d)
    forward=defaultdict(set)
    for ia,a in enumerate(keys):
        for ib in range(ia+1,len(keys)):
            b=keys[ib]
            if len(d[a]&d[b])>=16: forward[a].add(b)
    for a in keys:
        for b in sorted(forward.get(a,())):
            ab=d[a]&d[b]
            yield (a,b),ab
            both=forward[a]&forward.get(b,set())
            for c in sorted(both):
                abc=ab&d[c]
                if len(abc)<16:continue
                for f in sorted(both&forward.get(c,set())):
                    abcf=abc&d[f]
                    if len(abcf)>=16:yield (a,b,c,f),abcf
def common_add(x):
    for a,b,c,d in permutations(x):
        if len(c)>len(a) and c.endswith(a) and c[:-len(a)]+b==d:yield a,b,c,d
def enumerate_grid(cat,vocab,step):
    d=bases(vocab,step)
    sizes=Counter();mx=Counter();example={}
    for x,ends in joins(d):
        modes=[len(x)]
        if len(x)==4 and next(common_add(x),None):modes.append(5)
        for k in modes:
            sizes[k]+=1
            if len(ends)>mx[k]:
                mx[k]=len(ends)
                example[k]=' '.join(w[::step] for w in x)
    return dict(bank=cat,order=step,words=len(vocab),large_rows=len(d),
        pairs=sizes[2],max2_if16=mx[2],eg2=example.get(2,''),
        fours=sizes[4],max4_if16=mx[4],eg4=example.get(4,''),shared_q=sizes[5],max_q_if16=mx[5],egq=example.get(5,''))
if __name__=='__main__':
    vis,pa=data(True)
    print('forms',len(vis),'labels',sum(map(bool,vis.values())),'pairs',len(pa),flush=True)
    records=[]
    for cat,seq in books().items():
        vocab=set(w for _,s in seq for w in s if w!='#')
        for step in (1,-1):
            r=enumerate_grid(cat,vocab,step); records.append(r);print(r,flush=True)
    save('bank_grid.tsv',records)
