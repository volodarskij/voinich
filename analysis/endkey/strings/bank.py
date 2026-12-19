from pathlib import Path
import sys
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B.parent/'lexicon'))
from lex import collect
sys.path.insert(0,str(B.parent/'overlap'))
from shared import Counter,original,load,defaultdict,csv
from source import latin
sys.path.insert(0,str(B))
def write(name,header,rows):
    with (B/name).open('w',encoding='utf-8',newline='') as f:
        csv.writer(f,delimiter='\t',lineterminator='\n').writerows([header.split(),*rows])
def banks():
    base=latin()
    freq,med,_=collect()
    groups=[base,freq,{w for w in freq if freq[w]},{w for w in med if med[w]}]
    return {w:sum(1<<j for j,z in enumerate(groups) if w in z) for w in set(freq)|set(base)}
def linked(c):
    # Q and the initial letter of O must coincide for two different stems.
    data=defaultdict(set)
    for w in c:
        for i in range(1,len(w)-2):
            if w[i:] in c:
                q=w[:i]
                for j in range(i+2,len(w)):
                    data[q,w[i:j]].add(w[j:])
    return data
if __name__=='__main__':
    c=banks()
    print('forms',len(c),flush=True)
    table=linked(c)
    print('rows',len(table),sum(len(s) for s in table.values()),flush=True)
    for n in (1,2,4,5,7,9,20):
        counts=Counter((q,p[0]) for (q,p),s in table.items() if len(s)>=n)
        print(n,sum(counts.values()),sum(v*(v-1)//2 for v in counts.values()),counts.most_common(5),flush=True)
