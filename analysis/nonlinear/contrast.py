from pathlib import Path
import numpy as np,csv
D=Path(__file__).resolve().parent
with (D/'contrast.tsv').open('w') as f:
    out=csv.writer(f,delimiter='\t')
    out.writerow('book kind language last present total rate oddsRatioYR'.split())
    for book in ['ZL','IT']:
        with (D.parent/'modifiers'/(book+'.tsv')).open() as g:rows=list(csv.DictReader(g,delimiter='\t'))
        for kind in 'QD':
            for lang in 'AB':
                c=[]
                for x in 'yr':
                    a=[int(r['bit']) for r in rows if r['lang']==lang and r['kind']==kind and r['left'][-1]==x]
                    c.append((sum(a),len(a)))
                (a,b),(m,n)=c
                for x,(s,t) in zip('yr',c):
                    out.writerow([book,kind,lang,x,s,t,round(s/t,4),round(a*(n-m)/(m*(b-a)),3)])
