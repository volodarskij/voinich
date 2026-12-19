from small import *
from source import latin
from itertools import combinations
def datasets():
    counts=Counter(original())
    main=Counter({w:n for w,n in counts.items() if w not in SEEDS and set(w)<=set(TYPES)})
    yield 'open56',main
    doc=json.loads((LEX / check.P).read_text())
    fol=lambda a:re.match('f[0-9]+',a)[0]
    skip={fol(a) for group in doc for par in group for a in par}
    for v in ['ZL','IT']:
        z=Counter()
        for row in check.c.iv.read(v):
            if not row.kind.startswith('P') or fol(row.p) in skip:continue
            for w in row.words:
                seq=tuple(re.findall(r'c[ktpf]h|[cs]h|i{1,3}n|ee+|.',w))
                if len(seq)>=4 and set(seq)<=set(TYPES) and seq not in counts:z[seq]+=1
        yield v,z
def choices():
    return [(int(row['id']),{t:row[t] for t in TYPES}) for row in csv.DictReader((L/'six.tsv').open(),delimiter='\t')]
def main():
    c=latin();freq,med,_=collect()
    groups=dict(datasets());keys=choices()
    assert [len(u) for u in groups.values()]==[350,343,382]
    train=groups['open56']
    words=sorted(train,key=lambda w:(-train[w],w))
    allwords=set().union(*groups.values())
    extensions={};combos=[];perkey=[];top=[];singles=[]
    for label,bank in [('base',set(c)),('paradigms',set(freq)),('positive',{w for w in freq if freq[w]}),('medieval',{w for w in med if med[w]}),('union',set(c)|set(freq))]:
        for ns in [6,7]:
            valid=[(i,k) for i,k in keys if all(ek.decode(w,k) in bank for w in SEEDS[:ns])]
            if ns==6:
                q=SEEDS[-1]
                extra=sum(ek.decode(q,k) in bank for _,k in valid)
                print(label,'6->7',len(valid),extra)
            hits=defaultdict(int);results=[]
            for j,(i,k) in enumerate(valid):
                good={w for w in allwords if ek.decode(w,k) in bank}
                for w in good:hits[w]|=1<<j
                vals=[]
                for name,t in groups.items():
                    present=good&t.keys()
                    vals.extend([len(present),sum(t[w] for w in present)])
                results.append([i,*vals]);perkey.append([label,ns,i,*vals])
            trainbest=max(results,key=lambda v:(v[2],v[1],-v[0]))
            for m,(name,t) in enumerate(groups.items()):
                k=1+2*m
                mty=max(results,key=lambda v:v[k]);mtk=max(results,key=lambda v:v[k+1])
                top.append([label,ns,name,len(t),sum(t.values()),trainbest[0],trainbest[k],trainbest[k+1],mty[0],mty[k],mtk[0],mtk[k+1]])
            for w in words:
                singles.append([label,ns,ek.name(w),train[w],hits[w].bit_count(),len(valid)])
            for a,b in combinations(words[:30],2):
                ha,hb=hits[a],hits[b]
                if not ha or not hb:continue
                combos.append([label,ns,ek.name(a),ek.name(b),train[a],train[b],ha.bit_count(),hb.bit_count(),(ha&hb).bit_count()])
            print(label,ns,'chosen',trainbest,'ceiling',list(map(max,zip(*results)))[1:])
            if ns==7 or label=='union':
                print('leading',[(ek.name(w),train[w],hits[w].bit_count()) for w in words[:13]])
                print('first misses',[(ek.name(w),train[w]) for w in words if not hits[w]][:6])
                print('pairs',sorted([v for v in combos if v[0]==label and v[1]==ns and not v[-1]],key=lambda v:-sum(v[4:6]))[:4])
    write('forced.tsv','bank seeds form occurrences keys_passing total',singles)
    write('conflicts.tsv','bank seeds first second n1 n2 first_keys second_keys joint',combos)
    write('transfer.tsv','bank seeds sample types tokens selected types_hit tokens_hit best_types_id best_types best_tokens_id best_tokens',top)
    write('key_scores.tsv','bank seeds id open_types open_tokens ZL_types ZL_tokens IT_types IT_tokens',perkey)
if __name__=='__main__':main()
