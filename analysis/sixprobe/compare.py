"""Predict a masked start before eody from distribution of stems on other folios."""
from grid import check, LEX, json, Counter, defaultdict, csv, ROOT
from report import tsv
from math import log2
import re

def folio(x):
    return re.match('f[0-9]+',x)[0]

def main():
    data=json.loads((LEX / check.P).read_text())
    starts=[r['start'] for r in csv.DictReader((ROOT/'five.tsv').open(),delimiter='\t')]
    sample=[(folio(addr),words) for group in data for par in group for addr,words in par.items()]
    skip={p for p,words in sample}
    print('excluded for ZL and IT', sorted(skip))
    sets={'open56':sample}
    for v in ['ZL','IT']:
        sets[v]=[(folio(row.p),row.words) for row in check.c.iv.read(v) if row.kind.startswith('P') and folio(row.p) not in skip]
    out=[]
    for src,lines in sets.items():
        bypage=defaultdict(Counter)
        for fol,words in lines:
            bypage[fol].update(words)
        counts=sum(bypage.values(),Counter())
        print(src,'folios',len(bypage))
        for s in ('eedy','edy','ey','eey'):
            scores=[]
            for fol,row in sorted(bypage.items()):
                train=[counts[p+s]-row[p+s]+0.5 for p in starts]
                cost=sum(-row[p+'eody']*log2(n/sum(train)) for p,n in zip(starts,train))
                total=sum(row[p+'eody'] for p in starts)
                out.append((src,s,fol,total,cost))
                if total:scores.append((cost,total))
            N=sum(n for x,n in scores)
            print(s,N,len(scores),round(sum(x for x,n in scores)/N,4))
    tsv('cost.tsv','sample ending folio positions bits',out)
if __name__=='__main__': main()
