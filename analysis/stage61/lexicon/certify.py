"""Verify incompatibility and minimum cost to hit all recorded conflicts."""
from check import *
import csv
a,b,p,k,o,d=init()
z={name(w):w for w in a}
groups=[list(a)[:14]]
for line in Path('groups.txt').read_text().splitlines():
    groups.append([z[w] for w in line.split()])
for line in Path('opt.txt').read_text().splitlines():
    groups.append([z[w] for w in line.split()[2:]])
data=list(map(rows,json.loads(P.read_text())))
symbols=sorted(set(it.chain.from_iterable(flat(data[0]))))
def transfer(label,test,key,rest):
    full=dict(key)
    full.update(zip([x for x in symbols if x not in key],
                    sorted(set(range(29))-set(key.values()))))
    assert len(full)==len(set(full.values()))==29
    assert all(translation(w,full) in d for w in test)
    assert all(encode(translation(w,full))==tuple(full[x] for x in w) for w in test)
    held=[w for w in rest if w not in test]
    return dict(test=label,key={x:alpha[v] for x,v in full.items()},
                fitted=[[list(w),translation(w,full)] for w in test],
                held=len(held),dictionary=sum(translation(w,full) in d for w in held))
print('Dictionary',len(d),'excluding Macer',len(o))
print('Top 50 ms tokens',sum(a.values()))
print('Macer with known key',sum(translation(w,k) in d for w in p),
      'excluding source',sum(translation(w,k) in o for w in p),
      [translation(w,k) for w in p if translation(w,k) not in o])
print('Types and counts',[(name(w),v) for w,v in a.items()])
witnesses=[]
for lab,ws,rest in [('real13',list(a)[:13],a),('real14',list(a)[:14],a),
                    ('real50',a,a),('negative50',b,b),('positive50',p,p)]:
    ans,vis=solve(list(ws))
    print(lab,'SAT' if ans else 'UNSAT',vis)
    if ans:
        witness=transfer(lab,ws,ans,rest)
        witnesses.append(witness)
        if lab=='positive50':
            good=sum(translation(w,k)==translation(w,ans) for w in p)
            print('Exact synthetic top words at first solution',good)
            mac,_=setup()
            back={v:x for x,v in k.items()}
            test=[tuple(back[i] for i in encode(w)) for w in mac]
            held=[w for w in test if w not in p]
            def correct(record):
                return sum(''.join(record['key'][x] for x in w)==translation(w,k) for w in held)
            sample=transfer('synthetic',p,ans,test)
            print('Unseen forms tokens',len(held),'dictionary',sample['dictionary'],'exact',correct(sample))
            print('Known key on those tokens',correct(transfer('truth',p,k,test)))
        else:
            print('Extension',witness['dictionary'],'/',witness['held'])
with open('groups.tsv','w') as stream:
    writer=csv.writer(stream,delimiter='\t',lineterminator='\n')
    writer.writerow(['id','members','nodes','words','removals_proved_sat'])
    for j,g in enumerate(groups,1):
        ans,n=solve(g,1000000)
        assert ans is None
        sat=0
        if j in [2,3,4,5,len(groups)-2]:
            for w in g:
                small=[u for u in g if u!=w]
                key,v=solve(small,1000000)
                if key:
                    sat+=1
                    witnesses.append(transfer(f'{j} omit {name(w)}',small,key,a))
        writer.writerow([j,len(g),n,' '.join(map(name,g)),sat if sat else '-'])
        print('UNSAT',j,len(g),n,sat,flush=True)
Path('witnesses.json').write_text(json.dumps(witnesses,indent=1)+'\n')
def hit(weight):
    best={0:(0,())}
    for w in a:
        mask=sum(1<<j for j,g in enumerate(groups) if w in g)
        for bits,(cost,taken) in list(best.items()):
            val=(cost+weight[w],taken+(name(w),))
            if bits|mask not in best or val<best[bits|mask]:
                best[bits|mask]=val
    return best[(1<<len(groups))-1]
print('At least types',hit({w:1 for w in a}))
print('At least tokens',hit(a))
