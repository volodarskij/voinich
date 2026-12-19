from source import *
d=defaultdict(list)
for j in range(3):
    prefix='' if not j else f'fold{j}_'
    seen={w for r in books['ZL'] if fold[r.f]!=j for w in r.words}
    obs={b:Counter(w for r in rr if fold[r.f]==j for w in r.words) for b,rr in books.items()}
    for row in csv.DictReader(open(D/(prefix+'predictions.tsv')),delimiter='\t'):
        w=row['word']
        assert w not in seen and all(int(row[b])==obs[b][w] for b in books)
    for row in csv.DictReader(open(D/(prefix+'generation.tsv')),delimiter='\t'):
        d[tuple(row[k] for k in ['split','model','book','N'])].append(int(row['hits']))
t=table('summary.tsv','split model book N fold0 fold1 fold2 percent')
for key,v in d.items():
    t.writerow([*key,*v,100*sum(v)/(3*int(key[-1]))])
