"""Enumerate exact and one-miss solutions. Run with python3 -B test_rows.py."""
from pathlib import Path
from collections import defaultdict, Counter
from itertools import combinations
import csv
import sys
import re
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'sixprobe'))
from grid import check, load, rectangle, ROOT
from blocks import split
ROWS=['k','lk','ok','qok','ot','qot','ch','lch','sh','lsh','olch','otch']

def tsv(name,header,rows):
    with (HERE/name).open('w',encoding='utf-8',newline='') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow(header.split())
        out.writerows(rows)

def core(words,tails):
    before=defaultdict(set)
    for p,s in tails.items():
        if len(s)>=4:
            for i in range(1,len(p)):
                before[p[i:]].add(p[:i])
    for (q,o,a,b),shared in sorted(rectangle(words).items()):
        if len(shared)<4:continue
        for k,t in [(a,b),(b,a)]:
            five=tails[k]&shared
            if len(five)<4:continue
            for l in sorted(before[k]):
                common=five&tails[l+k]
                starts=(k,l+k,o+k,q+o+k,o+t,q+o+t)
                if len(common)<4 or len(set(starts))<6:continue
                key=(q,o,k,t,l)
                for ends in combinations(sorted(common),5):
                    yield key,starts,ends,0
                scores=Counter(s for p in starts for s in tails[p])
                for s in sorted(z for z,n in scores.items() if n==5):
                    for ends in combinations(sorted(common),4):
                        yield key,starts,tuple(sorted((*ends,s))),1

def score(starts,ends,words):
    return sum(p+s not in words for p in starts for s in ends)

def compute(words,control=None):
    tails=split(words)
    bytail=defaultdict(set)
    for p,endings in tails.items():
        for s in endings:
            bytail[s].add(p)
    counts=Counter()
    predictions=[]
    summary=[]
    planted=False
    for key,starts,ends,miss in core(words,tails):
        q,o,k,t,l=key
        assert score(starts,ends,words)==miss
        counts[6,miss]+=1
        # Even with one error, one side of C,LC must be a complete row.
        full=set.intersection(*(bytail[s] for s in ends))
        poss=full|{p[len(l):] for p in full if p.startswith(l) and len(p)>len(l)}
        valid=[]
        for c in sorted(poss):
            if c in starts or l+c in starts:continue
            cost=score((c,l+c),ends,words)
            if cost+miss<=1:
                valid.append((c,cost))
                counts[8,cost+miss]+=1
        if not miss:
            summary.append([*key,','.join(ends),','.join(c for c,n in valid if n==0),','.join(c for c,n in valid if n==1)])
        for c,cm in valid:
            for h,hm in valid:
                if miss+cm+hm>1:continue
                train=(*starts,c,l+c,h,l+h)
                if len(set(train))<10:continue
                m=miss+cm+hm
                counts[10,m]+=1
                future=(o+l+c,o+t+c)
                collision=len(set((*train,*future)))<12
                costs=[score((p,),ends,words) for p in future]
                if future[0] not in train and m+costs[0]<=1:counts[11,m+costs[0]]+=1
                if not collision and m+sum(costs)<=1:counts[12,m+sum(costs)]+=1
                predictions.append([*key,c,h,','.join(ends),m,*future,5-costs[0],5-costs[1],int(collision)])
                if control and (*key,c,h,ends)==control:
                    planted=(m,tuple(costs))
    return counts,summary,predictions,planted

def positive():
    q,o,k,t,l,c,h='di','o','pi','ru','ra','co','ha'
    ends=('ae','or','s','um','us')
    target=(q,o,k,t,l,c,h,ends)
    ps=(k,l+k,o+k,q+o+k,o+t,q+o+t,c,l+c,h,l+h,o+l+c,o+t+c)
    d={p+s for p in ps for s in ends}
    assert len(d)==60
    for drop in (None,0,7,10):
        sample=d-{ps[drop]+'or'} if drop is not None else d
        counts,_,_,found=compute(sample,target)
        expected=(int(drop in (0,7)),(int(drop==10),0))
        assert found==expected,(drop,found,expected)
        print('control',drop,found)

def main():
    positive()
    bank,_=load()
    small={w for ws in bank.values() for w in ws}
    full=small|set(re.findall('[a-z]+',check.normalize((ROOT/'../../data/ref/latin.txt').read_text())))
    assert (len(small),len(full))==(51269,54825)
    with (ROOT/'five.tsv').open() as f:
        amounts={row['start']:int(row['total']) for row in csv.DictReader(f,delimiter='\t')}
    total=[]
    for words in [small,full]:
        counts,summary,predictions,_=compute(words)
        print(len(words),counts)
        print('hidden rows',Counter(tuple(r[8:9]+r[11:]) for r in predictions))
        for n in (6,8,10,11,12):
            total.append([len(words),n,sum(amounts[s] for s in ROWS[:n]),counts[n,0],counts[n,1]])
        tsv(f'keys{len(words)}.tsv','Q O K T L ends C_zero_miss C_one_miss',summary)
        tsv(f'transfer{len(words)}.tsv','Q O K T L CH SH ends train_missing OLCH OTCH OLCH_hits OTCH_hits collision',predictions)
    tsv('counts.tsv','bank rows tokens exact exactly_one_missing',total)

if __name__=='__main__':main()
