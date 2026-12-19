from chain import FILES
from source import read
from collections import defaultdict
import csv

for book in FILES:
    groups = defaultdict(list)
    for r in read(book):
        if r.kind != 'P0':
            continue
        for i in range(1,len(r.words)-1):
            left,w,right = r.words[i-1:i+2]
            base = w.removeprefix('q')
            if not (left and right and base.startswith('o') and len(base)>1 and r.cuts[i-1:i+1]==['.','.']):
                continue
            groups[base,right].append((left,w,r,i))
    counts = [0,0,0]
    with open(book+'-similar.tsv','w') as f:
        out = csv.writer(f,delimiter='\t')
        out.writerow(['base','right','trend','id','left','word','hand','line'])
        for (base,right),rows in sorted(groups.items(),key=lambda g:-len(g[1])):
            sides = [[w.startswith('q') for l,w,r,i in rows if l.endswith('y')==flag] for flag in (True,False)]
            if not all(sides) or len({(r.p,r.line) for l,w,r,i in rows})!=len(rows):
                continue
            a,b = sides
            diff = sum(a)*len(b)-sum(b)*len(a)
            trend = (diff>0)-(diff<0)
            counts[trend+1]+=1
            for l,w,r,i in rows:
                out.writerow([base,right,trend,f'{r.p}.{r.line}.w{i+1}',l,w,r.hand,r.raw])
    print(book,counts)
