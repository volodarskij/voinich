"""Run python3 -B search.py after building scanner, from this directory."""
from pathlib import Path
from unittest.mock import patch
import csv, itertools, random, re, subprocess, sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import bank
EVA='oeaydiklrtnqshcpfmg'
assert len(set(EVA))==19

def write(file, header, rows):
    with (HERE/file).open('w',newline='') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow(header.split());out.writerows(rows)

def targets():
    with patch.object(bank,'write'):lib=bank.sources()
    starts={'Liber_Genesis':['inprincipio','fiatlux','creauitdeus'],
            'Liber_Psalmorum':['beatusuir','dixitdominus','dominusregitme','misereremei',
                              'deusdeusmeus','caelienarrant','laudatedominum'],
            'Evangelium_Secundum_Matthaeum':['paternosterqui','beatipauperes','libergenerationis'],
            'Evangelium_Secundum_Joannem':['inprincipio','etuerbumcaro'],
            'Canticum_Canticorum':['osculeturme'],'Liber_Ecclesiastes':['uanitasuanitatum'],
            'Apocalypsis':['apocalypsis']}
    for k in ['pliny_XX','pliny_XXI','pliny_XXII','pliny_XXIII','pliny_XXIV','pliny_XXV',
              'celsus_I','celsus_II','isidore_IV','isidore_XVII']+[f'macer-{i:02}' for i in range(1,11)]:
        starts[k+'@0']=['']
    for src,ls in starts.items():
        for prefix in ls:
            s=lib[src]; p=s.index(prefix)
            yield src,p,s[p:p+20]
    for s in ['ave maria gratia plena dominus tecum','in nomine patris et filii et spiritus',
              'in nomine domini nostri iesu christi','gloria patri et filio et spiritui',
              'sancta maria mater dei ora pro nobis','salve regina mater misericordiae',
              'credo in deum patrem omnipotentem','gloria in excelsis deo et in terra',
              'haec herba calida est et sicca','recipe de ista herba et coque',
              'contra dolorem capitis accipe','aqua vitae est medicina']:
        yield 'manual','-',s.replace(' ','')[:20]

def queries():
    for src,p,s in targets():
        assert len(s)==20
        for abc in ('abcdefghiklmnopqrstuxyz','abcdefghiklmnopqrstuwxyz','abcdefghijklmnopqrstuvwxyz'):
            t=s if len(abc)==26 else s.replace('j','i').replace('v','u')
            assert set(t)<=set(abc)
            for rev,base,bit in itertools.product((0,1), repeat=3):
                letters=abc[::-1] if rev else abc
                bits=''.join(format(letters.index(c)+base,'05b')[::-1 if bit else 1] for c in t)
                yield src,p,s,letters,base,'LSB' if bit else 'MSB',bits

def channels(book,rng,shuffle):
    for page,lines in book.items():
        words=[]
        for name,line in lines:
            known=[w for w in line if w]
            if shuffle:rng.shuffle(known)
            it=iter(known)
            words.extend(next(it) if w else '' for w in line)
        for group,(_,seg) in enumerate(itertools.groupby(words,bool)):
            part=list(seg)
            if not part[0]:continue
            for ch,text in [('all',''.join(part)),('first',''.join(w[0] for w in part)),
                            ('last',''.join(w[-1] for w in part))]:
                for d in (1,-1):yield page,group,ch,d,text[::d]

def probe(bits,rng):
    a=list(EVA);rng.shuffle(a)
    codes=[a[:9],a[9:]]
    more=random.Random(bits)
    pool=[c.copy() for c in codes]
    seq=[]
    for b in map(int,bits):
        opts=codes[b]
        seq.append(opts.pop() if opts else more.choice(pool[b]))
    assert len(set(seq[:40]))==19
    return ''.join(seq)

def verify(q,s):
    key={}
    for i,(a,b) in enumerate(zip(s,q)):
        if key.setdefault(a,b)!=b:return i
    return min(len(q),len(s))

def main():
    qs=list(queries())
    write('targets.tsv','id source start text alphabet base bits sequence',[(i,*q) for i,q in enumerate(qs)])
    head=str(len(qs))+'\n'+'\n'.join(q[-1] for q in qs)+'\n'
    rng=random.Random(62101)
    books={k:bank.old.book(k) for k in ('ZL','IT')}
    controls=[]
    for i in range(24):
        ix=rng.randrange(len(qs)//24)*24+i
        s=probe(qs[ix][-1],rng)
        controls.append((ix,s))
    results=[];best=[];details=[];checks=[]
    for rep in range(-1,20):
        if rep==-1:rows=[('control',i,0,'all',1,s) for i,s in controls]
        else:rows=[(v,*x) for v,b in books.items() for x in channels(b,rng,rep>0)]
        inp=head+f'{rep} {len(rows)}\n'+'\n'.join(row[-1] for row in rows)+'\n'
        out=subprocess.run([HERE/'scanner'],input=inp,text=True,capture_output=True,check=True)
        for line in out.stdout.splitlines():
            kind,_,*fields=line.split()
            nums=list(map(int,fields))
            if kind=='M':
                idx,start,ix,n=nums
                if rep<0:
                    if start==0 and rows[idx][1]==ix and n==60:checks.append(ix)
                else:
                    s=rows[idx][-1][start:start+100]
                    target=qs[ix][-1]
                    match=verify(target,s)
                    assert match>=n
                    key=dict(zip(s[:40],target[:40]))
                    prediction=''.join(key.get(ch,'?') for ch in s[40:60])
                    details.append((*rows[idx][:-1],start,ix,n,match,s[:60],prediction,target[40:60]))
                continue
            pairs,fit,full,held,mx,idx,start,ix=nums
            s=rows[idx][-1][start:start+100]
            assert verify(qs[ix][-1],s)==mx
            results.append((rep,pairs,fit,full,held,mx,mx//5))
            best.append((rep,*rows[idx][:-1],start,ix,s[:mx],qs[ix][2][:mx//5]))
            print(*results[-1],flush=True)
        if rep==-1:
            assert sorted(checks)==sorted(i for i,s in controls)
            assert held>=24
    write('results.tsv','rep comparisons fit40 compatible60 predicted60 max_bits max_letters',results)
    write('best.tsv','rep version page segment channel direction offset query eva letters',best)
    write('hits.tsv','version page segment channel direction offset query bits max_bits eva prediction expected',details)
    write('controls.tsv','query eva',[*controls])

if __name__=='__main__':main()
