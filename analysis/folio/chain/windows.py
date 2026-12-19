import csv,re
from collections import Counter
from chain import D,FILES
from source import write

for b in FILES:
    gaps=Counter()
    windows=[]
    with open(D/f'{b}-aligned.tsv') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            x,y=r['lineA'].split(),r['lineB'].split()
            assert len(x)==len(y)==len(r['mask'])
            for m in re.finditer('(?<==)[^=]+(?==)',r['mask']):
                gaps[len(m[0])]+=1
                if m[0]=='~':
                    i=m.start()
                    windows.append(dict(A=r['A'],B=r['B'],left=x[i-1],wordA=x[i],wordB=y[i],right=x[i+1]))
    write(D/f'{b}-windows.tsv',windows)
    print(b,len(windows),gaps[1],gaps[2],sum(gaps.values()))

with open(D/'IT-windows.tsv') as f:
    it=set(f)
with open(D/'ZL-windows.tsv') as f, open(D/'shared.tsv','w') as dest:
    dest.writelines(row for row in f if row in it)
