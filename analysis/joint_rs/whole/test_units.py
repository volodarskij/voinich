"""Exact joint book/code lookup for word, endpoint and orthographic syllable units."""
import os, sys, json, csv, re, bisect, itertools, random
from pathlib import Path
from array import array
from functools import lru_cache
sys.dont_write_bytecode = True
os.environ.update(OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', OMP_NUM_THREADS='1')
import numpy as np
D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent),str(D.parents[1]/'sha_meaning')]
from manuscript import templates, edges, norm
from reading import bank

def library():
    yield from bank(True)
    for line in (D.parent/'extra/books.jsonl').read_text().splitlines():
        r=json.loads(line)
        def token(w):
            w=norm(w)
            return w.replace('j','i').replace('v','u') if r['lang']=='latin' else w
        yield 'extra_'+r['lang'],r['id'],list(filter(None,map(token,r['text'].replace('#',' # ').split())))

@lru_cache(maxsize=30000)
def syllables(w):
    # Orthographic proxy. Leave one consonant for the onset of the next nucleus.
    starts=[m.start() for m in re.finditer('[aeiouy]+',w)]
    bounds=[0]+[k-1 for k in starts[1:]]+[len(w)]
    return [w[a:b] for a,b in zip(bounds,bounds[1:])]

def pack(records,mode):
    codes={}; raw=array('I'); idx=[]; sizes=[]
    for family,book,words in records:
        if mode=='syllable' and family=='Hebrew':continue
        for j,(ok,g) in enumerate(itertools.groupby(words,lambda w:w!='#')):
            if not ok:continue
            start=len(raw)
            for w in g:
                units=syllables(w) if mode=='syllable' else [w if mode=='word' else w[0] if mode=='first' else w[-1]]
                for u in units:raw.append(codes.setdefault(u,len(codes)))
            count=len(raw)-start
            if count<54:del raw[start:]
            else:
                idx.append((start,family,book,j,count))
                sizes.append(count)
    return np.frombuffer(raw,dtype=np.uint32),idx,list(codes),sizes

def inspect(data,sizes,tasks):
    for direct in (1,-1):
        x=data if direct==1 else data[::-1].copy()
        end=np.cumsum(sizes if direct==1 else sizes[::-1],dtype=np.int32)
        remain=np.repeat(end,np.diff(end,prepend=0))-np.arange(len(x),dtype=np.int32)
        for case,(ls,n) in tasks.items():
            pairs=[(i,j) for i,j,*_ in edges(ls,n)]
            tr=[(i,j) for i,j in pairs if j<n]
            fixed=[(i,j) for i,j in pairs if i<n<=j]
            later=[(i,j) for i,j in pairs if j>=n]
            size=len(x)-n+1
            score=np.zeros(size,np.int16)
            for i,j in tr:score+=x[i:i+size]==x[j:j+size]
            score[remain[:size]<n]=-1
            valid=np.count_nonzero(score>=0)
            hits=np.count_nonzero(score==len(tr))
            score[remain[:size]<n+36]=-1
            full=np.count_nonzero(score>=0)
            if not full:continue
            p=int(score.argmax())
            best=int(score[p]);ties=np.count_nonzero(score==best)
            exact=np.flatnonzero(score==len(tr))
            passed=sum(all(x[i+k]==x[j+k] for i,j in later) for k in exact)
            predicted=sum(x[i+p]==x[j+p] for i,j in fixed)
            addr=p if direct==1 else len(x)-1-p
            yield (case,direct,n,len(tr),valid,hits,full,len(exact),passed,best,ties,
                   len(fixed),predicted,addr,x[p:p+n+36],ls)

def main():
    tasks=templates()
    assert len(tasks)==33
    records=list(library())
    with (D/'search.tsv').open('w') as f,(D/'segments.tsv').open('w') as g,(D/'positive.tsv').open('w') as h:
        log,seg,pos=[csv.writer(z,delimiter='\t',lineterminator='\n') for z in [f,g,h]]
        log.writerow('unit case direction n checks starts exact full full_exact passed best ties fixed correct family book segment offset0 train_values test_values'.split())
        seg.writerow('unit family book segment size'.split())
        pos.writerow('unit direction family book segment offset0 checks exact full_exact passed fixed correct'.split())
        for unit in ('word','first','last','syllable'):
            data,idx,vocab,sizes=pack(records,unit)
            for _,fam,book,j,count in idx:seg.writerow([unit,fam,book,j,count])
            # A real source is recoded under opaque symbols, with singleton homophones.
            source=max((row for row in idx if row[1]=='extra_italian'),key=lambda r:r[-1])
            start,fam,book,j,count=source
            for d in (1,-1):
                n=60
                for offset in range(0,count-96):
                    block=data[start+offset:start+offset+96][::d]
                    if n-len(set(block[:n]))>=8 and sum(k in set(block[:n]) for k in block[n:])>=5:break
                else:raise RuntimeError('control')
                ids={}; keys=[str(ids.setdefault(k,len(ids))) if i%17 else 'u'+str(i) for i,k in enumerate(block)]
                ctr={'positive':([keys[i:i+12] for i in range(0,96,12)],60)}
                rows=list(inspect(data,sizes,ctr))
                match=[r for r in rows if r[1]==d][0]
                assert match[8] and match[9]==match[3] and match[11]==match[12] and match[11]>0
                assert match[13]==start+offset+(95 if d<0 else 0)
                pos.writerow([unit,d,fam,book,j,offset,match[3],match[5],match[7],match[8],*match[11:13]])
            for row in inspect(data,sizes,tasks):
                *info,p,values,ls=row
                start,fam,book,j,count=idx[bisect.bisect_right(idx,(p,chr(0x10FFFF)))-1]
                n=info[2]
                assert 0<=p-start+info[1]*(len(values)-1)<count
                tokens=sum(ls,[])
                assert info[9]==sum(values[tokens.index(w)]==values[k] for k,w in enumerate(tokens[:n]) if w and tokens.index(w)!=k)
                to_text=lambda block:' '.join(vocab[c] for c in block)
                log.writerow([unit,*info,fam,book,j,p-start,to_text(values[:n]),to_text(values[n:])])
            print(unit,len(data),flush=True)
if __name__=='__main__':main()
