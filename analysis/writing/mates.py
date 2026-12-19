"""Independent implementation of Dominik (2026) raw matching and linked-orientation controls.
No author scripts or estimated plaintext are used. See MATES_PLAN.md.
"""
from pathlib import Path
from zipfile import ZipFile
from math import log,fsum,isclose,factorial
from collections import Counter,defaultdict
from itertools import permutations
import csv,io,re,json,sys
from orders import cosine,prepared,parse,write,readtab,sha256,mean

DOM='ee9fb56f5a5fb063ebd45d970f99835938dd72a80a76d9272176d32c8ec05645'
MODES=['raw','hand','theme','herbal','noncentral']
def archive(base):
    src=base/'dom.zip'
    if src.is_file():
        assert sha256(src.read_bytes()).hexdigest()==DOM
        with ZipFile(src) as z:
            assert sha256(z.read('ZL3b-n.txt')).digest()==sha256((base/'ZL3b-n.txt').read_bytes()).digest()
            def data(name):return list(csv.DictReader(io.StringIO(z.read(name).decode('utf-8-sig'))))
            candidates=sorted({w['surface'] for w in data('candidate_features_v1.csv')})
            pairs=[(w['quire'],w['leaf_a'],w['leaf_b']) for w in data('codicological_manifest_COLLATION_SUPPORTED_v1.csv') if w['primary_inclusion']=='YES']
            write('mates_input.tsv',[dict(panel=k) for k in candidates])
            write('mates_pairs.tsv',[dict(quire=q,a=a,b=b) for q,a,b in pairs])
    return ([r['panel']for r in readtab('mates_input.tsv')],[(r['quire'],r['a'],r['b']) for r in readtab('mates_pairs.tsv')])

def tokenize(path,panel_map,parser):
    out=defaultdict(Counter)
    if parser=='study':
        for ln in path.read_text().splitlines():
            mo=re.match(r'^\s*<(f\d+[rv])\.\d+,([^>]*)>\s*(.*)',ln)
            if not mo:continue
            k,tag,s=mo.groups()
            if not re.search(r'(?:^|[,+=*])P\d',tag) or '=Pt' in tag:continue
            s=re.sub(r'<[^>]*>|\[[^]]*\]|\{[^}]*\}',' ',s)
            words=re.findall(r'[a-z]{2,}',s.lower())
            if words:out[k].update(words)
    else:
        for k,lines in prepared(parse(path,panel_map)).items():
            if not re.fullmatch(r'f\d+[rv]',k):continue
            for line in lines:out[k].update(t for t in line if len(t)>=2)
    return {k:v for k,v in out.items() if v}

def tfidf(data,names):
    picked=sorted(set(names).intersection(data))
    freq=Counter(w for p in picked for w in data[p])
    rarity={w:1+log((len(picked)+1)/(n+1)) for w,n in freq.items() if n>1}
    vectors={p:Counter({w:c*rarity[w] for w,c in data[p].items() if w in rarity}) for p in picked}
    return vectors,len(rarity)

def faces(a,b):return (('f'+a+'v','f'+b+'r'),('f'+a+'r','f'+b+'v'))

def blocks(qab,ps,mode):
    groups=defaultdict(list)
    for q,a,b in qab:
        codes=[ps[s] for side in faces(a,b) for s in side]
        if mode=='noncentral' and int(b)==1+int(a):continue
        if mode=='herbal' and any(v['theme']!='растения' for v in codes):continue
        prefix=(q,)
        if mode!='raw':prefix+=tuple((v['hand'],v['currier']) for v in codes)
        if mode in ('theme','herbal','noncentral'):prefix+=tuple(v['theme'] for v in codes)
        groups[prefix].append((a,b))
    return [(g[0],x) for g,x in groups.items() if len(x)>=2]

def merge(first,second):
    result=Counter()
    for a,n in first.items():
        for b,t in second.items():
            result[a+b]+=t*n
    return result

def permutation_test(lookups,linked):
    # For each block, j[i] is the estimated correct label for left-side i.
    # A null assignment is uniformly distributed over within-block bijections.
    dist=Counter({0:1});target=0;count=0
    for tables in lookups:
        n=len(tables[0])
        for table in tables:
            count+=len(table);target+=sum(i==j for i,j in enumerate(table))
        for sub in ([tables] if linked else [[t] for t in tables]):
            block=Counter(sum(g[i]==j for g in sub for i,j in enumerate(o)) for o in permutations(range(n)))
            assert sum(block.values())==factorial(n)
            dist=merge(dist,block)
    total=sum(dist.values())
    high=sum(v for k,v in dist.items() if k>=target)
    expected=sum(k*v for k,v in dist.items())/total
    return dict(n=count,correct=target,expected=expected,permutations=total,as_high=high,share=high/total),dist

def run(base):
    names,pairs=archive(base)
    assert len(pairs)==27 and len(names)==201
    ps={p['panel']:p for p in readtab('panels.tsv')}
    actual={(s['quire'],s['lower'],s['higher'])for s in readtab('sheets.tsv') if s['leaves_left']=='2'}
    assert set(pairs)<=actual
    logrows=[];results=[];distros=[];byquire=[]
    for src,file in [('ZL','ZL3b-n.txt'),('IT','IT2a-n.txt')]:
        assert sha256((base/file).read_bytes()).hexdigest()==next(r['sha256'] for r in readtab('inputs.tsv') if r['filename']==file)
        for parser in ('study','orders'):
            vectors,vocab=tfidf(tokenize(base/file,ps,parser),names)
            complete=[t for t in pairs if all(k in vectors for orient in faces(*t[1:]) for k in orient)]
            assert len(complete)==27
            for mode in MODES:
                ref=dict(src=src,parser=parser,mode=mode,idf_pages=len(vectors),vocabulary=vocab)
                ba=blocks(complete,ps,mode)
                lookups=[];foldpred=[];observed=[]
                for no,(q,block) in enumerate(ba,1):
                    n=len(block)
                    matrices=[[],[]]
                    marks=[[],[],[]]
                    ranks=[[],[],[]]
                    for i,(a,b) in enumerate(block):
                        for h in range(2):
                            srcpage=faces(a,b)[h][0]
                            matrices[h].append([cosine(vectors[srcpage],vectors[faces(c,d)[h][1]]) for c,d in block])
                        for h in range(3):
                            scores=matrices[h][i] if h<2 else [mean(x) for x in zip(matrices[0][i],matrices[1][i])]
                            options=[faces(c,d)[h][1] if h<2 else 'f'+d for c,d in block]
                            ranking=sorted(range(n),key=lambda j:(-scores[j],options[j]))
                            best=ranking[0];rr=ranking.index(i)+1
                            marks[h].append(best);ranks[h].append(rr)
                            logrows.append(dict(**ref,block=no,quire=q,sheet=a+'/'+b,side=['v-r','r-v','joint'][h],choices=n,
                                left=faces(a,b)[h][0] if h<2 else 'f'+a,actual=options[i],first=options[best],
                                rank=rr,correct=int(best==i),actual_score=round(scores[i],9),best_score=round(scores[best],9),
                                margin=round(scores[best]-scores[ranking[1]],9),n_tied=sum(abs(z-scores[best])<1e-12 for z in scores)))
                            if h<2:observed.append((scores[i],rr))
                    lookups.append(marks[:2]);foldpred.append(marks[2:])
                    byquire.append(dict(**ref,block=no,quire=q,choices=n,sheets=' '.join(a+'/'+b for a,b in block),
                          hit_inside=ranks[0].count(1),hit_outside=ranks[1].count(1),hit_joint=ranks[2].count(1)))
                if (src,parser,mode)==('ZL','study','raw'):
                    assert len(observed)==54 and sum(rr==1 for _,rr in observed)==33
                    assert isclose(mean(x for x,_ in observed),0.2573551926733448,abs_tol=1e-10)
                    assert isclose(mean(rr for _,rr in observed),1.7037037037037037,abs_tol=1e-10)
                for test,vectors_used,linked in [('separate',lookups,False),('linked',lookups,True),('joint',foldpred,True)]:
                    result,dist=permutation_test(vectors_used,linked)
                    results.append(dict(**ref,test=test,blocks=len(ba),**result))
                    distros.extend(dict(src=src,parser=parser,mode=mode,test=test,hits=k,ways=v)for k,v in sorted(dist.items()))
    write('mates_top.tsv',logrows)
    write('mates_summary.tsv',results)
    write('mates_exact.tsv',distros)
    write('mates_groups.tsv',byquire)

if __name__=='__main__':run(Path(sys.argv[1]))
