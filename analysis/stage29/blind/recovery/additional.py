"""Cross-row and parity-group tests beyond the first two passes."""
from core import *
from partition import gf_candidates

def lateral(rows):
    for i,j in [(i,j)for i in range(8)for j in range(8)]:
        for lab,fn in (('eq',str),('length',len),('initial',lambda w:w[0]),('final',lambda w:w[-1])):
            vals=[(fn(a[i]),fn(b[j])) for a,b in zip(rows,rows[1:])]
            for op,pred in (('=',lambda u,v:u==v),('>',lambda u,v:u>v),('<',lambda u,v:u<v)):
                yield f'prev[{i}]{op}now[{j}].{lab}',pack([False]+[pred(a,b) for a,b in vals])
    for i in range(8):
        yield f'copy[{i}]',pack([False]+[b[i] in a for a,b in zip(rows,rows[1:])])

def extras(rows,abc):
    groups=defaultdict(dict)
    for i,col in enumerate(zip(*rows)):
        c=str(i)
        groups['len'][c]=pack(len(w)%2 for w in col)
        groups['sumord'][c]=pack(sum(map(ord,w))%2 for w in col)
        for k in range(3,8):
            groups[f'len>={k}'][c]=pack(len(w)>=k for w in col)
        for ch in abc:
            groups[f'#{ch}'][c]=pack(w.count(ch)%2 for w in col)
            groups[f'first={ch}'][c]=pack(w[0]==ch for w in col)
            groups[f'last={ch}'][c]=pack(w[-1]==ch for w in col)
    groups['adjacent_copy']={str(i):pack(row[i]==row[i+1]for row in rows) for i in range(7)}
    groups['vertical_copy']={str(i):pack([False]+[a[i]==b[i]for a,b in zip(rows,rows[1:])]) for i in range(8)}
    return groups

def analyze_extra(num):
    rows=load(num)
    abc=gram(rows)
    lateral_hits=search(lateral(rows),TRAIN)[0]
    grouped_hits=defaultdict(list)
    for name,cols in extras(rows,abc).items():
        for msg,sol in gf_candidates(cols,TRAIN):
            grouped_hits[msg].append((name,sol))
    stats={}
    for i,j in combinations(range(8),2):
        pairs=[(row[i],row[j])for row in rows]
        same=sum(a==b for a,b in pairs)
        tied=sum(len(a)==len(b)for a,b in pairs)
        if tied in (0,len(rows)) or same>50:
            stats[f'{i},{j}']=[same,tied]
    prof=[dict(types=len(set(col)),starting_q=sum(w.startswith('q')for w in col),ending_y=sum(w.endswith('y')for w in col))for col in zip(*rows)]
    print(num,'previous row',repr(lateral_hits)[:90],'group',repr(dict(grouped_hits))[:100],stats,flush=True)
    return dict(previous=lateral_hits,grouped=grouped_hits,counts_equal_and_same_length=stats,positions=prof)

if __name__=='__main__':
    data={num:analyze_extra(num)for num in IDS}
    (BASE/'extra.json').write_text(json.dumps(data,indent=2))
