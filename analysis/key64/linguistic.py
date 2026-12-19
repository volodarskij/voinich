"""Language models trained independently of the ciphertext and of hidden controls."""
from pathlib import Path
import numpy as np
from collections import Counter,defaultdict
import os,json,sys,hashlib,random,itertools,csv
from functools import lru_cache
B=Path(__file__).resolve().parent
D=B.parent/'delta63'
sys.path.insert(0,str(D))
from core import ABC as EVA,tsv,read_tsv,sha,pages,iv
WEST='abcdefghilmnopqrstu'
GERMAN='abcdefghilmnoprstuw'
HEBREW='abcdefghijklmnopqrstuv'
HEBREF='אבגדהוזחטיכלמנסעפצקרשת'
TRANSLATIONS={'la':dict(j='i',v='u',w='u',k='c',y='i',z='s',x='cs'),
'de':dict(j='i',v='u',k='c',y='i',z='s',x='cs',q='c'),
'he':{},'h19':{'p':'a','o':'u','i':'v'}}
TRANSLATIONS['it']=TRANSLATIONS['la']
ALPH={'la':WEST,'de':GERMAN,'it':WEST,'he':HEBREW,'h19':''.join(x for x in HEBREW if x not in TRANSLATIONS['h19'])}
ORDER=('la','it','de','he','h19')
assert all(len(ALPH[x])==19 for x in ORDER if x!='he')
SPLIT=('ACEGM','BDFHIJNOQS','T')
def normalize(lang,s):
    seq=s.translate(str.maketrans(TRANSLATIONS[lang]))
    assert set(seq)<=set(ALPH[lang])
    return seq
def readable(lang,s):
    return s if lang not in ('he','h19') else s.translate(str.maketrans(HEBREW,HEBREF))
def encode(abc,s):
    x=s.encode('ascii') if type(s)==str else s
    return np.frombuffer(x.translate(bytes.maketrans(abc.encode(),bytes(range(len(abc))))),dtype=np.uint8)
@lru_cache(None)
def corpora():
    result={lang:[[],[]] for lang in ORDER}
    for r,s in zip(read_tsv(D/'out/catalog.tsv'),(D/'corpus/book.txt').read_text().splitlines()):
        k=r['source']
        if k.startswith('west.Dante'):
            result['it'][0].append((k+'[90000:]',normalize('it',s[90000:])))
            result['it'][1].append((k+'[:90000]',normalize('it',s[:90000])))
        elif k.startswith('west.'):
            result['la'][int(k.startswith('west.macer'))].append((k,normalize('la',s)))
        elif k.startswith('heb.'):
            for tag in ('he','h19'):result[tag][int(k=='heb.JER')].append((k,normalize(tag,s)))
        elif k.startswith('recipe.'):
            result['de'][int(k in ('recipe.wo7','recipe.wo8','recipe.wo9'))].append((k,normalize('de',s)))
        elif k.startswith('herb.'):result['de'][0].append((k,normalize('de',s)))
    return result
def tokens(seq,k,n):
    if len(seq)<n:return np.empty(0,dtype=np.int32)
    idx=seq[:len(seq)-n+1].astype(np.int32)
    for i in range(1,n):idx*=k;idx+=seq[i:len(idx)+i]
    return idx
def histogram(x,k,n):
    if len(x)<n:return np.zeros(k**n,dtype=np.int64)
    ix=tokens(x,k,n)
    good=np.ones(len(ix),dtype=bool)
    for j in range(n):good&=x[j:j+len(ix)]<k
    return np.bincount(ix[good],minlength=k**n)
def build():
    index=[]
    with (B/'models/scores.bin').open('wb') as f:
        np.uint32(len(ORDER)).tofile(f)
        for tag in ORDER:
            abc=ALPH[tag];k=len(abc)
            for i,parts in enumerate(corpora()[tag]):
                for name,s in parts:index.append([tag,'hold' if i else 'train',name,len(s),hashlib.sha256(s.encode()).hexdigest()])
            tr,ho=corpora()[tag]
            x=encode(abc,'|'.join(t for name,t in tr))
            p=np.full(k,1/k)
            print(tag,abc,sum(map(lambda t:len(t[1]),tr)),sum(map(lambda t:len(t[1]),ho)),flush=True)
            np.uint32(k).tofile(f)
            for n,alpha in enumerate((2,6,9,12,16),1):
                hist=histogram(x,k,n)
                prior=p if n==1 else np.tile(p,k)
                counts=hist+alpha*prior
                p=counts/np.repeat(counts.reshape(-1,k).sum(axis=1),k)
                assert np.isfinite(p).all()
                if n==1:p.astype(np.float64).tofile(f)
                if n==2:backoff=np.log2(p)
                if n==3:(np.log2(p)*0.85+0.15*np.tile(backoff,k)).astype(np.float64).tofile(f)
                if n==5:
                    logp=np.log2(p).astype(np.float32)
                    np.save(B/f'models/{tag}.npy',logp)
                    logp.tofile(f)
    tsv(B/'out/training.tsv','lang split source symbols sha256',index)
def source(tag):
    return ''.join(t for k,t in corpora()[tag][1])
if __name__=='__main__':build()
