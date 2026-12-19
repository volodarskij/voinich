"""Post-hoc nearest-neighbour and position comparisons on the same test pairs."""
from collections import Counter, defaultdict
from functools import lru_cache
import csv
from math import log
import random
import re

from boundaries import eo_case
from corpora import load
from pairs import build
from experiment import FOLDS, TEST_SEED, cases, split
from report import credit


def adjacent_log_ratio(train):
    # Predict up to 3 characters on the right, one by one. For each predicted
    # character back off from a 3-char left suffix to 2, 1, and no left word.
    # Likewise going backwards. Fixed prior strength of five observations.
    def one_direction(reverse):
        counts = defaultdict(Counter)
        for _, _, row in train:
            for a,b in zip(row, row[1:]):
                if not a or not b:
                    continue
                if reverse:
                    a,b=b[::-1],a[::-1]
                for i,c in enumerate(b[:3]):
                    for k in range(0, min(len(a),3)+1):
                        counts[(a[len(a)-k:],b[:i])][c] += 1
        totals={key:sum(hist.values()) for key,hist in counts.items()}

        @lru_cache(None)
        def ratio(a,b):
            result=0.
            for i,c in enumerate(b[:3]):
                key=('',b[:i])
                marginal=(counts[key][c]+.5)/(totals.get(key,0)+13)
                p=marginal
                for k in range(1, min(len(a),3)+1):
                    key=(a[-k:],b[:i])
                    p=(counts[key][c]+5*p)/(totals.get(key,0)+5)
                result += log(p/marginal)
            return result
        return ratio

    forward, backward = one_direction(False), one_direction(True)

    def edge(a,b):
        if not a or not b:
            return 0.
        return forward(a[-3:],b[:3]) + backward(b[:3][::-1],a[-3:][::-1])

    def margin(a,i,b,j):
        def change(line, edits):
            total = 0.
            for k in {v for z in edits for v in (z-1,z)}:
                if 0<=k<len(line)-1:
                    total += edge(line[k],line[k+1])-edge(edits.get(k,line[k]), edits.get(k+1,line[k+1]))
            return total
        if b:
            d=change(a,{i:b[j]})+change(b,{j:a[i]})
        else:
            d=change(a,{i:a[j],j:a[i]})
        return round(d,9)
    return margin


def relative_position(train, right):
    counts=defaultdict(Counter)
    distance = lambda r,i: len(r)-i-1 if right else i
    for _,_,row in train:
        for i,w in enumerate(row):
            hits = re.findall(r'(?:ch|sh)([eo])',w)
            if len(hits)==1:
                counts[distance(row,i)][hits[0]]+=1
    def odds(row,i):
        c=counts[distance(row,i)]
        return (c['e']+.5)/(c['o']+.5)
    def score(a,i,b,j):
        # Obtain the e position from the original pair, not from slot order.
        sign=1 if re.search(r'(?:ch|sh)([eo])',a[i])[1]=='e' else -1
        return sign*(odds(a,i)-odds(b or a,j))
    return score


def main():
    with open('colab/local_checks.csv','w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['source','task','model','n','correct_with_half_ties','ties','accuracy_pct'])
        for source in ('zl','it','latin','shuffle'):
            rows=load(source)
            examples=list(cases(rows,random.Random(TEST_SEED)))
            pairs=build(rows) if source in ('zl','it') else []
            results=defaultdict(list)
            for held in FOLDS:
                tr,_=split(rows,held)
                adjacent=adjacent_log_ratio(tr)
                results['main','adjacent3'] += [adjacent(*r[3]) for r in examples if r[0] in held]
                if not pairs:
                    continue
                for model,fn in [('adjacent3',adjacent), ('from_left',relative_position(tr,False)),
                                 ('from_right',relative_position(tr,True))]:
                    for r in pairs:
                        if r[0] not in held:
                            continue
                        a,i,b,j=eo_case(r)
                        m=fn(a,i,b,j)
                        assert abs(m + fn(r[5],i,r[6],j))<1e-7
                        results['eo',model].append(m)
            for (task,model),vals in results.items():
                points=sum(map(credit,vals))
                assert len(vals)==(len(examples) if task=='main' else 103)
                writer.writerow([source,task,model,len(vals),points,vals.count(0),round(100*points/len(vals),2)])


if __name__ == '__main__':
    main()
