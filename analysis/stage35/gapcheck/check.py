"""Re-estimate the gap contrast and audit the contribution of one-letter tokens."""
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from iv import read

N = 19999

def load(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f, delimiter='\t'))

def save(name, table):
    with (HERE/name).open('w') as f:
        out = csv.DictWriter(f, fieldnames=table[0], delimiter='\t', lineterminator='\n')
        out.writeheader()
        for row in table:
            out.writerow({k:round(float(v), 8) if isinstance(v, (float, np.floating)) else v
                          for k,v in row.items()})

def corpus(book, join):
    result = {'.': [], '<->': []}
    alphabet = set()
    for r in read(book,join):
        if r.kind not in ('P0', 'P1'):
            continue
        for w in r.words:
            if w:
                alphabet.update([w[-1],w[0]])
        for i,(x,y,cut) in enumerate(zip(r.words, r.words[1:], r.cuts), 1):
            if x and y and cut in result:
                result[cut].append((r.q,r.p,r.name,i,x,y))
    return result['.'], result['<->'], sorted(alphabet)

def valid(row, minimum=1, drop_end='', drop_start=''):
    x,y = row[-2:]
    return (min(len(x), len(y)) >= minimum and x[-1] not in drop_end
            and y[0] not in drop_start)

def trained(dots, quire, alphabet, old=False):
    counts = Counter((x[-1], y[0]) for q,p,line,i,x,y in dots if quire != q)
    m = np.array([[counts[a,b] for b in alphabet] for a in alphabet])
    if old:
        return np.log2(m + 0.5)
    prior = (m.sum(0)+0.5)/(m.sum()+len(alphabet)*0.5)
    return np.log2((m+10*prior)/(m.sum(1,keepdims=True)+10)/prior)

def rng(tag):
    return np.random.default_rng(int(hashlib.sha256(tag.encode()).hexdigest()[:12],16))

def matrix(rows, letters, weights):
    left = [letters.index(x[-1]) for *_,x,y in rows]
    right = [letters.index(y[0]) for *_,x,y in rows]
    return weights[np.ix_(left,right)]

def grouped(rows):
    by=defaultdict(list)
    for r in rows:
        by[r[:2]].append(r)
    return {k:g for k,g in by.items() if len(g)>=2}

def exchanges(rows,m):
    diagonal = np.diag(m)
    return diagonal[:,None]+diagonal[None,:]-m-m.T

def sum_parts(book, rows, m):
    # The sum over i < j of pairwise swap losses divided by n equals
    # trace(M) - sum(M)/n even if multiple rows share a boundary symbol.
    n=len(m)
    loss = exchanges(rows,m)
    assert abs(np.triu(loss,1).sum()/n - (m.trace()-m.sum()/n)) < 1e-8
    for i,j in zip(*np.triu_indices(n,1)):
        a,b = rows[i],rows[j]
        if not (valid(a,2) and valid(b,2)):
            tag='one_letter'
        elif not (valid(a,2,'sy','a') and valid(b,2,'sy','a')):
            tag='other_s_y_a'
        else:
            tag='remaining'
        parts[book,tag] += [1, loss[i,j]/n]

def examples(book, rows, m):
    loss = exchanges(rows,m)
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        if a[2] == b[2]:
            continue
        examples_out.append(dict(book=book, panel=a[1],
           a=a[2]+'.w'+str(a[3]), left1=a[4], right1=a[5],
           b=b[2]+'.w'+str(b[3]), left2=b[4], right2=b[5],
           difference=loss[i,i+1]))

def test(book, mode, role, groups, alphabet, weights):
    rand=rng(book+mode+role)
    quire=defaultdict(lambda:np.zeros(2))
    sims=np.zeros(N)
    active=0
    for (q,p),rows in groups.items():
        m=matrix(rows,alphabet,weights[q])
        n=len(rows)
        gain=m.trace()-m.sum()/n
        quire[q] += [n,gain]
        if role=='gap':
            if mode=='baseline':
                sum_parts(book,rows,m)
            if mode=='strict':
                examples(book,rows,m)
        if np.max(np.abs(m-m[:,0:1]-m[0:1,:]+m[0,0]))<1e-10:
            continue
        active+=n
        inds=np.arange(n)
        for start in range(0,N,2000):
            end=min(start+2000,N)
            perm=rand.permuted(np.broadcast_to(inds,(end-start,n)),axis=1)
            sims[start:end] += m[inds,perm].sum(1)-m.sum()/n
    data=np.array(list(quire.values()))
    total,gain=data.sum(0)
    boot=data[rand.integers(len(data),size=(N,len(data)))].sum(1)
    lo,hi=np.quantile(boot[:,1]/boot[:,0],[.025,.975])
    p=(1+(sims>=gain-1e-9).sum())/(N+1)
    row=dict(book=book,mode=mode,role=role,n=int(total),active=active,panels=len(groups),
             quires=len(quire),positive=sum(v[1]>1e-8 for v in quire.values()),
             sum=gain,bits=gain/total,lo=lo,hi=hi,p=p)
    summary.append(row)
    for q,(k,s) in sorted(quire.items()):
        details.append(dict(book=book,mode=mode,role=role,q=q,n=int(k),gain=s))
    print(book,mode,role,int(total),round(gain/total,5),round(lo,5),round(hi,5),p,flush=True)
    return row

def compare29(gaps, alphabet):
    old_rows=[(r['quire'],r['panel'],r['loc'],int(r['pos']),r['left'],r['right'])
              for r in load('stage29_gaps.tsv') if r['quire']!='A']
    assert len(set(old_rows))==len(old_rows)
    old=set(old_rows)
    new=set(r for g in grouped(gaps).values() for r in g)
    old_dots=[(r.q,r.p,r.name,i,x,y) for r in read('ZL') if r.kind=='P0' and r.lang in 'AB'
              for i,(x,y,cut) in enumerate(zip(r.words,r.words[1:],r.cuts),1)
              if x and y and cut=='.']
    old_model={q:trained(old_dots,q,alphabet,True) for q in set(x[0] for x in old)}
    gain=0.
    for (q,p),rows in grouped(old_rows).items():
        m=matrix(rows,alphabet,old_model[q])
        gain += m.trace()-m.sum()/len(m)
    prev=next(r for r in load('stage29_summary.tsv') if r['test']=='ZL_gap')
    assert len(old)==int(prev['n']) and abs(gain-float(prev['logsum']))<1e-6
    save('overlap.tsv', [dict(only29=len(old-new),both=len(old&new),only35=len(new-old),
        added_A=sum(t[0]=='A' for t in new-old),old_sum=gain,
        informative29=sum(map(len,grouped(old_rows).values())))])
    save('identity.tsv',[dict(quire=q,panel=p,line=line,pos=i,left=x,right=y,
          stage29=int(t in old),stage35=int(t in new))
          for t in sorted(old|new) for q,p,line,i,x,y in [t]])

def analyze(book):
    for join in (False,True):
        dots,gaps,alphabet=corpus(book,join)
        if book=='ZL' and not join:
            compare29(gaps,alphabet)
        settings=[('join_two',2,'','')] if join else [
            ('baseline',1,'',''),('test_two',2,'',''),('two',2,'',''),
            ('two_no_s',2,'s',''),('two_no_sa',2,'s','a'),
            ('strict',2,'sy','a'),('three',3,'','')]
        for mode,minimum,ends,starts in settings:
            ok=lambda t:valid(t,minimum,ends,starts)
            train=dots if mode=='test_two' else list(filter(ok,dots))
            groups=grouped(filter(ok,gaps))
            weights={q:trained(train,q,alphabet) for q in set(q for q,p in groups)}
            result=test(book,mode,'gap',groups,alphabet,weights)
            if mode=='baseline':
                prev=next(r for r in load('stage35_stats.tsv')
                          if r['book']==book and r['role']=='gap' and r['shift']=='0')
                assert int(prev['n'])==result['n'] and abs(float(prev['bits'])-result['bits'])<1e-6
            if mode in ('two','strict'):
                controls=grouped(t for t in train if t[:2] in groups)
                test(book,mode,'dot',controls,alphabet,weights)

if __name__=='__main__':
    summary,details,examples_out=[],[],[]
    parts=defaultdict(lambda:np.zeros(2))
    for book in ('ZL','IT'):
        analyze(book)
    save('effects.tsv',summary)
    save('by_quire.tsv',details)
    save('examples.tsv',sorted(examples_out,key=lambda r:(r['book'],r['difference'])))
    save('decomposition.tsv',[dict(book=k,class_name=t,swaps=int(n),gain=s)
                               for (k,t),(n,s) in parts.items()])
