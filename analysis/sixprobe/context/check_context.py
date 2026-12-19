"""Position and adjacent-word checks. Run with python3 -B check_context.py"""
import json, random, re, sys, unicodedata, csv
from collections import Counter
from pathlib import Path
from unittest.mock import patch

D = Path(__file__).resolve().parent
BASE = D.parents[1]
sys.path.insert(0,str(BASE/'stage61'))
import corpus61 as corpus

seeds = 'qokeedy qokedy oteedy qokar qotaiin qokey'.split()
extra = 'qokeey okeedy okedy oteey otedy qotedy qoteedy qoteey qokaiin qokain qokal okeey'.split()
key = dict(q='p',o='a',k='r',ee='t',e='i',d='u',y='s',t='c',a='e',r='nt',iin='m')
def reading(w):
    return ''.join(key.get(z,'?') for z in re.findall(r'c[ktpf]h|[cs]h|i{1,3}n|ee+|.', w))

data = json.loads((BASE/'open56/data.json').read_text())
lines = [(split, addr, row) for split,part in enumerate(data) for par in part for addr,row in par.items()]
def norm(w):
    v=''.join(a for a in unicodedata.normalize("NFKD",w.lower()) if not unicodedata.combining(a))
    return v.replace('j','i').replace('v','u').replace('w','uu')
with patch.object(corpus,'save'):
    lib=[[norm(w) for w in book] for book in corpus.historic().values()]
lat = Counter(z for row in lib for z in row)
pairs = Counter((x,y) for row in lib for x,y in zip(row,row[1:]))
ms = Counter((x,y) for _,_,row in lines for x,y in zip(row,row[1:]) if '?' not in x+y)
assert sum(1 for z in lat if re.fullmatch('[a-z]+',z)) == 51269
with (D/'positions.tsv').open('w') as f, (D/'examples.tsv').open('w') as g:
    tab=csv.writer(f, delimiter='\t',lineterminator='\n')
    log=csv.writer(g, delimiter='\t',lineterminator='\n')
    tab.writerow('form decoded latin_count n first56 rest221 initial final paragraphs pages avg_relative_index'.split())
    log.writerow('form part locus position length left right'.split())
    for w in seeds+extra:
        pts=[(s,addr,i,row) for s,addr,row in lines for i,z in enumerate(row) if z==w]
        for s,addr,i,row in pts:
            log.writerow([w,s,addr,i+1,len(row),row[i-1] if i>0 else '^',row[i+1] if i+1<len(row) else '$'])
        parcount=sum(any(w in row for row in par.values()) for part in data for par in part)
        dec=reading(w)
        tab.writerow([w,dec,lat[dec] if '?' not in dec else '-',len(pts),
            *(sum(s==u for s,*_ in pts) for u in (0,1)),sum(i==0 for s,addr,i,row in pts),
            sum(i==len(row)-1 for s,addr,i,row in pts),parcount,len({addr.split('.')[0] for _,addr,_,_ in pts}),
            round(sum((i+.5)/len(row) for s,addr,i,row in pts)/len(pts),4)])
with (D/'pairs.tsv').open('w') as f:
    tab=csv.writer(f, delimiter='\t',lineterminator='\n')
    tab.writerow(['pair','frequency','reading','Latin_pair_count','positions'])
    for (x,y),n in ms.most_common():
        if x not in seeds+extra[:1] or y not in seeds+extra[:1]:continue
        pos=[addr+'#'+str(i+1) for _,addr,row in lines for i,p in enumerate(zip(row,row[1:])) if p==(x,y)]
        tab.writerow([x+' '+y,n,reading(x)+' '+reading(y),pairs[reading(x),reading(y)],' '.join(pos)])
print('Latin tokens',sum(lat.values()),'consecutive pairs',sum(pairs.values()),'equal pairs',sum(n for (x,y),n in pairs.items() if x==y),
      'equal triples',sum(x==y==z for row in lib for x,y,z in zip(row,row[1:],row[2:])))
print('Voynich tokens',sum('?' not in w for _,_,row in lines for w in row),'consecutive pairs',sum(ms.values()),
      'equal pairs',sum(n for (x,y),n in ms.items() if x==y),
      'equal triples',sum(x==y==z and '?' not in z for _,_,row in lines for x,y,z in zip(row,row[1:],row[2:])))
for strip, words in [(False,seeds),(False,seeds+extra[:1]),(True,seeds),(True,seeds+extra[:1])]:
    lines_now=[r for r in lines if not strip or not r[1].startswith('f108')]
    ms=Counter((x,y) for _,_,row in lines_now for x,y in zip(row,row[1:]) if '?' not in x+y)
    print('without f108' if strip else 'all folios')
    group=set(words)
    observed=Counter({(x,y):n for (x,y),n in ms.items() if x in group and y in group})
    same=sum(n for (x,y),n in observed.items() if x==y)
    good=sum(n for (x,y),n in observed.items() if pairs[reading(x),reading(y)])
    print(len(group),'forms',sum(observed.values()),'pairs',len(observed),'distinct',same,'equal',good,'attested in Latin')
    # Randomly reassign positions within each line, keeping unreadable tokens fixed.
    valid=[]
    for _,addr,row in lines_now:
        idx=[i for i,w in enumerate(row) if '?' not in w]
        groupitems=[w for w in row if w in group]
        if len(groupitems)>=2: valid.append((idx,groupitems))
    rng=random.Random(13751)
    trials=4999
    totals=[]
    for _ in range(trials):
        near=repeat=0
        for idx,items in valid:
            pos=dict(zip(rng.sample(idx,len(items)),items))
            for i,z in pos.items():
                if i+1 in pos:
                    near+=1
                    repeat+=pos[i+1]==z
        totals.append((near,repeat,near-repeat))
    for name,obs,null in zip(['all','same','different'],[sum(observed.values()),same,sum(observed.values())-same],zip(*totals)):
        print(name,obs,'null mean',round(sum(null)/trials,3),'null >= observed',sum(q>=obs for q in null),'/',trials)
