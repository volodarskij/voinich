"""GKS 79 2º equality pattern versus Voynich zodiac. Python 3, no downloads."""
import sys,csv,hashlib,itertools,datetime,string
from pathlib import Path
from collections import Counter,defaultdict
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B.parents[1]/'stage38'));sys.dont_write_bytecode=True
import iv
assert hashlib.sha256((B/'PLAN.md').read_bytes()).hexdigest()==(B/'plan.sha256').read_text()[:64]
def table(name,cols,rows):
    with (B/name).open('w') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n'); out.writerow(cols.split()); out.writerows(rows)
cal={(int(m),int(d)):int(k) for m,d,k in list(csv.reader((B/'days.tsv').open(),delimiter='\t'))[1:]}
start=datetime.date(2001,1,1)
def date(m,d,i=0):
    t=datetime.date(2001,m,d)+datetime.timedelta(i)
    return t.month,t.day
assert len(cal)==365 and all(cal[date(1,1,c-1)]==c<=i+1 for i,c in enumerate(cal.values()))
panels=['f70v2','f70v1 f71r','f71v f72r1','f72r2','f72r3','f72v3','f72v2','f72v1','f73r','f73v']
def dataset(book):
    loci=iv.read(book)
    out={}
    for r in loci:
        if r.kind=='Lz' and r.name!='f70v2.33':
            out[r.name]=''.join(r.words) if all(r.words) else ''
    return out
z=dataset('ZL'); it=dataset('IT')
addr=[]
for p in panels:
    names=[]
    for a in z:
        if a.split('.')[0] in p.split():
            names.append(a)
            if a=='f72r2.19':names.append('-Gemini')
    if p=='f70v2': names.append('-Pisces')
    assert len(names)==30
    addr.extend(names)
assert all(a in it for a in addr if a[0]!='-')
books={book:[x.get(a,'') for a in addr] for book,x in [('ZL',z),('IT',it)]}
books['agree']=[a if a==b else '' for a,b in zip(*books.values())]
dts={name:[date(m-delta,20 if delta else 1,j) for m in range(3,13) for j in range(30)] for name,delta in [('month',0),('offset',1)]}
table('loci.tsv','sign day address ZL IT month_class offset_class',[[i//30+1,i%30+1,addr[i],books['ZL'][i],books['IT'][i],*[cal[v[i]] for v in dts.values()]] for i in range(300)])
def chunks(s):
    return {s[i:i+3] for i in range(len(s)-2)}
def exact_tail(vals):
    dist=Counter({0:1})
    for v in vals:
        new=Counter()
        for a,b in itertools.product(dist,v):new[a+b]+=dist[a]
        dist=new
    obs=sum(v[0] for v in vals);total=sum(dist.values());assert total==30**5
    return obs,sum(c for score,c in dist.items() if score>=obs),sum(c*score for score,c in dist.items())/total,max(dist)
summary=[];trials=[];detail=[];shifts=[]
letters=string.ascii_lowercase
def tag(k):return ''.join(letters[(k//p)%26] for p in (676,26,1))
def score(name,data,dates,classes):
    earlier=defaultdict(list)
    for i,w in enumerate(data[:150]):
        if w: earlier[classes[i]].append(i)
    patterns={k:{data[j] for j in js} for k,js in earlier.items()}
    tri={k:set.union(*(chunks(s) for s in ws)) for k,ws in patterns.items()}
    outcomes=defaultdict(list);hits=defaultdict(set);n=0;covered=set()
    for lo in range(150,300,30):
        for kind in ('exact','trigram'):outcomes[kind].append([])
        for shift in range(30):
            counters=Counter()
            for j in range(30):
                idx=lo+j; k=classes[idx];w=data[lo+(j+shift)%30]
                if not w or k not in patterns:continue
                eq=w in patterns[k]; shared=chunks(w)&tri[k]
                counters['exact']+=int(eq); counters['trigram']+=int(bool(shared))
                if shift==0:
                    n+=1;covered.add(k)
                    for sub in shared:hits[k,sub].add(lo)
                    if name in books:
                        detail.append([mode,name,'%02d-%02d'%dates[idx],k,addr[idx],w,
                          ' '.join(addr[t]+'='+data[t] for t in earlier[k]),int(eq),','.join(sorted(shared))])
            for kind in outcomes:
                outcomes[kind][-1].append(counters[kind])
        shifts.append([mode,name,panels[lo//30],*map(lambda k:','.join(map(str,outcomes[k][-1])),outcomes)])
    repeats=len({k for (k,g),marks in hits.items() if len(marks)>1})
    for kind,vals in outcomes.items():
        obs,tail,mean,best=exact_tail(vals)
        summary.append([mode,name,kind,n,len(covered),obs,tail,tail/30**5,mean,best,repeats])
        if name=='code' or (name=='variable' and kind=='trigram'):assert obs==n
for mode,dates in dts.items():
    classes=[cal[day] for day in dates]
    for view,data in books.items():score(view,data,dates,classes)
    for name in ['code','variable']:
        seq=[(tag(c)+('' if name=='code' else str(i))) if books['ZL'][i] else '' for i,c in enumerate(classes)]
        score(name,seq,dates,classes)
table('scores.tsv','mode edition rule tested syllables success tail p mean best repeated_triples_classes',summary)
table('predictions.tsv','mode edition month_day class test_address test_label source_labels exact shared',detail)
table('shifts.tsv','mode edition panel exact_shifts trigram_shifts',shifts)
bound=[]
for book,data in books.items():
    words=list(filter(None,data))
    for group,vals in [('year',cal.values()),('Mar-Dec',[k for (m,d),k in cal.items() if m>=3])]+[(mode,[cal[d] for d in dates]) for mode,dates in dts.items()]:
        bound.append([book,len(words),len(set(words)),group,len(set(vals)),max(0,len(set(words))-len(set(vals)))])
table('bound.tsv','edition readable types calendar syllables min_exceptions',bound)
def match(data):
    choices=defaultdict(set)
    for i,w in enumerate(data):
        if w:choices[w].update(k for (m,d),k in cal.items() if m==3+i//30)
    def augment(w,visited):
        for k in sorted(choices[w]):
            if k in visited:continue
            visited.add(k)
            if k not in assign or augment(assign[k],visited):
                assign[k]=w
                return True
        return False
    assign={}
    for w in sorted(choices):augment(w,set())
    return len(choices),len(assign),len(choices)-len(assign)
table('month_bound.tsv','edition types matched exceptions',[[b,*match(v)] for b,v in books.items()])
scan=[];events=[]
for name,kind in [('agree','prefix5'),('ZL','exact')]:
    labels=books[name]
    possible=[(i,j) for i,j in itertools.combinations(range(300),2) if labels[i] and labels[j] and
        (labels[i]==labels[j] if kind=='exact' else len(labels[i])>=5 and labels[i][:5]==labels[j][:5])]
    for k in range(30):
        classes=[cal[3+i//30,1+(i+k)%30] for i in range(300)]
        found=[(i,j) for i,j in possible if classes[i]==classes[j]]
        scan.append([name,kind,k,len(possible),len(found)])
        if k==0:
            for i,j in found:events.append([name,kind,classes[i],addr[i],labels[i],addr[j],labels[j]])
table('scan.tsv','edition rule rotation comparable hits',scan)
table('observations.tsv','edition rule class first label1 second label2',events)
# Optimistic bound without fixing order within the two five-month periods.
train=Counter(v for (m,d),v in cal.items() if 3<=m<=7)
test=Counter(v for (m,d),v in cal.items() if m>=8)
both=train.keys()&test.keys()
over=[]
for name,labels in books.items():
    missingtrain=sum(train.values())-sum(map(bool,labels[:150]))
    missingtest=sum(test.values())-sum(map(bool,labels[150:]))
    need=max(0,len(both)-missingtrain-missingtest)
    got=sum(bool(w) and w in labels[:150] for w in labels[150:])
    over.append([name,len(both),missingtrain,missingtest,need,got])
table('overlap.tsv','edition common_classes absent_training absent_test necessary_min observed',over)
