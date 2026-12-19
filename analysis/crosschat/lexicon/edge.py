from lex import *
for ed in ['ZL','IT']:
    rows={r.name:r for r in read(ed) if r.kind=='P0'}
    def dist(loc):
        name,j=loc.split('_')
        return len(rows[name].words)-int(j)
    for rule in 'ei':
        g=defaultdict(list)
        for d in load(D/f'{ed}_{rule}_apart.tsv'):
            a,b=map(dist,[d['long_at'],d['short_at']])
            if {a,b}=={0,1}:g[d['q']].append(a==1)
        print(ed,rule,sum(map(sum,g.values())),sum(map(len,g.values())),[(q,sum(v),len(v)) for q,v in g.items()])
