"""Repeat mining with localized changes. Comparisons only within continuous fragments."""
from collections import defaultdict, Counter
import csv, re, random, sys
from itertools import groupby, combinations
from functools import lru_cache
from chains import BASE, sample, makegraph, table, read
from scan import words, SOURCE
MODES=['ZL','IT','ZL+']
M1={'f75r','f75v','f84r','f84v'}
NORMAL=['e','i','ei','kt']
TRIALS=999


def sections(mode):
    # The break on either side of an illustration cuts the string.
    # Preserve the ordinal number in the unnested EVA line for lookup.
    data=read(mode)
    with SOURCE.open(encoding='UTF-8') as fp:
        for record in csv.DictReader(fp,delimiter='\t'):
            key=record['locus']
            if key not in data:continue
            kind,seq=data[key]
            if not kind.startswith('P'):continue
            src=record[mode[:2]]
            start=0
            pieces=re.split(r'<->|<~>',re.sub(r'<![^>]*>','',src))
            rows=[words(p,mode.endswith('+')) for p in pieces]
            # Splitting on a drawing next to another separator can create a
            # placeholder in scan.read. Reconcile positions of actual groups.
            restored=[x for row in rows for x in row]
            assert [x for x in seq if x]==[x for x in restored if x],(key,src,rows,seq)
            offsets=iter(i for i,v in enumerate(seq) if v)
            for row in rows:
                for good,block in groupby(row,bool):
                    if not good: continue
                    part=tuple(block)
                    pos=[next(offsets) for _ in part]
                    assert pos[-1]==pos[0]+len(pos)-1
                    yield record['page'],key,pos[0]+1,part


@lru_cache(maxsize=None)
def change(w,rule):
    if 'e' in rule:w=re.sub('ee+','e',w)
    if 'i' in rule:w=re.sub('ii+','i',w)
    if rule=='kt':w=w.replace('t','k')
    return w


def variants(a,b,rule):
    if rule=='kt':return sum(x!=y for x,y in zip(a,b))
    return sum(abs(len(m)-len(n)) for m,n in zip(
        re.findall('['+rule+']+',a),re.findall('['+rule+']+',b))) if rule!='ei' else distance(a,b)


def distance(a,b):
    # Runs of e and i may be directly adjacent.
    return sum(abs(len(x[0])-len(x[1])) for x in zip(
               re.findall('e+|i+',a),re.findall('e+|i+',b)))


def observed(mode,lines):
    hits=[]; agg=[]
    for rule in NORMAL:
        norm=[(p,k,i,ws,tuple(change(w,rule) for w in ws)) for p,k,i,ws in lines]
        for n in range(3,1+max(len(row[3]) for row in lines)):
            groups=defaultdict(list)
            for p,k,i,ws,t in norm:
                for j in range(len(t)-n+1):
                    groups[t[j:j+n]].append((p,k,i+j,ws[j:j+n]))
            count=Counter()
            for s,places in groups.items():
                if len(places)<2:continue
                for (p,a,i,x),(q,b,j,y) in combinations(places,2):
                    if a==b:continue
                    idx=[z for z in range(n) if x[z]!=y[z]]
                    delta=sum(variants(x[z],y[z],rule) for z in idx)
                    edit=len(idx)==1 and 0<idx[0]<n-1 and delta==1
                    for branch in ('full','no_M1'):
                        if branch=='no_M1' and (p in M1 or q in M1):continue
                        count[branch,'any']+=1
                        if x!=y:count[branch,'changed']+=1
                        if edit:count[branch,'single']+=1
                    if n>=4 or edit:
                        hits.append([mode,rule,n,' '.join(s),a,i,' '.join(x),b,j,' '.join(y),
                                ','.join(str(z+1) for z in idx),delta,int(edit),int(p in M1 or q in M1)])
            for branch in ('full','no_M1'):
                agg.append([mode,rule,n,branch,*[count[branch,k] for k in ('any','changed','single')]])
            if not count:break
    return agg,hits


def index(lines):
    ids={}; code={}; data=defaultdict(list)
    for p,k,i,ws in lines:
        for w in ws:
            if w not in ids:
                num=len(ids)+1
                ids[w]=num
                code[num]=change(w,'e'),len(w),w
        data[p].append((k,tuple(ids[w] for w in ws)))
    roots={}; tr={0:0}
    for num,(root,l,w) in code.items():
        tr[num]=roots.setdefault(root,len(roots)+1)
    return data,tr,code


def measure(data,tr,code):
    seen={}; counts=[0]*4
    for p,rows in data.items():
        m1=p in M1
        for line,ws in rows:
            if len(ws)<5:continue
            t=tuple(map(tr.get,ws))
            for j in range(len(t)-4):
                key=t[j:j+5]
                if key in seen:
                    for m2,prev,v in seen[key]:
                        if prev==line:continue
                        w=ws[j:j+5]
                        counts[1]+=1
                        counts[3]+=int(not m1 and not m2)
                        if w[0]!=v[0] or w[-1]!=v[-1]:continue
                        diff=[i for i in (1,2,3) if w[i]!=v[i]]
                        if len(diff)!=1:continue
                        a=code[w[diff[0]]][2];b=code[v[diff[0]]][2]
                        if variants(a,b,'e')!=1:continue
                        counts[0]+=1
                        counts[2]+=int(not m1 and not m2)
                else:seen[key]=[]
                seen[key].append((m1,line,ws[j:j+5]))
    return counts


def run(mode,trials=TRIALS):
    lines=list(sections(mode))
    agg,hits=observed(mode,lines)
    table('shape_'+mode+'.tsv','mode normalized width subset pairs changed_pairs one_internal',agg)
    table('shape_hits_'+mode+'.tsv','mode normalized width form line1 start1 text1 line2 start2 text2 different_positions cost one_internal M1',hits)
    print(mode,[(q,n,branch,z,x,y) for m,q,n,branch,z,x,y in agg if n>=5 and z and branch=='full'],flush=True)
    data,tr,code=index(lines)
    graphs={p:([k for k,_ in rows],makegraph([s for k,s in rows])) for p,rows in data.items()}
    obs=measure(data,tr,code)
    for row in agg:
        m,q,n,branch,z,x,y=row
        if q=='e' and n==5:
            j=2*int(branch=='no_M1')
            assert obs[j:j+2]==[y,z],(obs,row)
    rand=random.Random(751584+MODES.index(mode))
    series=[obs]
    print('observed',obs,flush=True)
    for it in range(trials):
        fake={p:list(zip(labels,sample(g,rand),strict=True)) for p,(labels,g) in graphs.items()}
        series.append(measure(fake,tr,code))
    names='one_e all_e one_e_noM1 all_e_noM1'
    table('shape_null_'+mode+'.tsv','trial '+names,((i,*x) for i,x in enumerate(series)))
    stats=[]
    for name,lst in zip(names.split(),zip(*series)):
        real,*s=lst
        ge=sum(x>=real for x in s)
        stats.append([mode,name,real,round(sum(s)/trials,5),max(s),ge,trials,round((ge+1)/(trials+1),6)])
    table('shape_test_'+mode+'.tsv','mode metric observed mean max ge trials tail',stats)
    print(stats,flush=True)


if __name__=='__main__':
    for m in sys.argv[1:] or MODES:run(m)
