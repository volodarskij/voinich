"""Recheck the three fixed keys directly on local normalized transcriptions."""
import csv,re,sys
from pathlib import Path
from collections import defaultdict, Counter
from bisect import bisect_right
D=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(D.parents[1]/'sha_meaning'))
from reading import bank,read
keys={k:{} for k in ('K041760','K041761','K041762')}
with open(D.parent/'readings/candidates.tsv') as f:
    for r in csv.DictReader(f,delimiter='\t'):
        if r['key_id'] in keys:keys[r['key_id']][r['eva']]=r['reading']
rows={n:w for n,(kind,w) in read('ZL+').items() if kind.startswith('P') and len(w)>=6 and all(w)}
docs={(g,b):w for g,b,w in bank(True)if g in ('Latin','Vulgata')}
texts={b:''.join(w)for b,w in docs.items()}
def find(words,key,d=1):
    """Match overlaps and the repeated unknowns, with no cross-book hits."""
    pieces=[];cap={}
    for x in words[::d]:
        if x in key:pieces.append(key[x])
        elif x in cap:pieces.append('(?P=g%d)'%cap[x])
        else:
            cap[x]=len(cap)
            pieces.append('(?P<g%d>[a-z])'%cap[x])
    regex=re.compile('(?=(%s))'%''.join(pieces))
    for book,s in texts.items():
        for m in regex.finditer(s):
            hit=m[1][::d]
            mapping=dict(zip(words,hit))
            assert all(mapping[x]==c and key.get(x,c)==c for x,c in zip(words,hit))
            yield book,m.start(),hit,mapping

def save(path,fields,data):
    with (D/path).open('w',encoding='utf8',newline='')as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow(fields.split());out.writerows(data)

def context(book,start,n):
    """Report letter offsets and a 4-word margin around each hit."""
    words=docs[book]
    end=start+n;offs=[0]
    for w in words:offs.append(offs[-1]+len(w))
    a=bisect_right(offs,start)-1;b=bisect_right(offs,end-1)-1
    return (a+1,start-offs[a]+1,b+1,end-offs[b],' '.join(words[max(0,a-4):b+5]))

def verify():
    base=keys['K041760']
    assert all(len(k)==20 and set(k)==set(base) for k in keys.values())
    assert {x for x in base if any(k[x]!=base[x]for k in keys.values())}=={'dalkedy'}
    pair=('f78r.8','f83v.2')
    records=[];joined=[];evidence={}
    for d in (1,-1):
        for name in pair:
            w=rows[name]
            assert 'dalkedy'not in w
            evidence[name,d]=list(find(w,base,d))
            for book,start,hit,m in evidence[name,d]:
                records.append((name,d,' '.join(w),m['shedy'],*book,start+1,hit[::d],hit,*context(book,start,len(w))))
    fields='locus direction eva shedy collection source start source_letters eva_order first_word first_char last_word last_char context'
    save('nine.tsv',fields,[r for r in records if r[1]==1 and r[4]=='Latin'])
    save('addresses.tsv',fields,records)
    for extended in (False,True):
        for d,e in ((1,1),(-1,-1),(1,-1),(-1,1)):
            a,b=([z for z in evidence[n,r] if extended or z[0][0]=='Latin']for n,r in zip(pair,(d,e)))
            s,t=({m['shedy']for *_,m in z}for z in (a,b))
            fits=[]
            for bk,p,h,m in a:
                for bk2,p2,h2,m2 in b:
                    if bk==bk2 and p<p2+len(h2) and p2<p+len(h):continue
                    if all(m[x]==m2[x]for x in m.keys()&m2.keys()):fits.append((p,p2))
            joined.append(('Latin+Vulgata' if extended else 'Latin',d,e,len(a),len(b),*[''.join(sorted(x))or '-'for x in (s,t,s&t)],len(fits)))
    save('joins.tsv','bank direction78 direction83 n78 n83 shedy78 shedy83 intersection compatible_pairs',joined)
    assert joined[0][3:7]==(3,6,'an','cipt')
    # Positive control from an actual location, with two novel repeated classes.
    trials=[]
    for d in (1,-1):
        book=('Latin','macer-66');start=119
        sample=texts[book][start:start+10][::d]
        words=['tag'+x for x in sample];key={'tag'+x:x for x in sample if x not in 'pi'}
        hits=list(find(words,key,d))
        assert any(b==book and pos==start and h==sample and m['tagp']=='p' and m['tagi']=='i' for b,pos,h,m in hits)
        trials.append((d,*book,start+1,sample,' '.join(words),' '.join(key.get(x,'_')for x in words),len(hits),1))
    save('positive.tsv','direction collection source start sample input fixed hits recovered',trials)

def coverage():
    base=keys['K041760']
    totals=[];summary=[]
    eligible=[n for n,w in rows.items()if sum(x in base for x in w)>=4]
    assert len(eligible)==43
    held=[n for n in eligible if not all(x in base for x in rows[n])]
    assert all('dalkedy' not in rows[n]for n in held)
    for d in (1,-1):
        for name in eligible:
            w=rows[name]
            for label,k in (keys.items() if 'dalkedy'in w else [('all',base)]):
                hits=Counter(book[0]for book,*_ in find(w,k,d))
                totals.append((name,label,d,len(w),sum(x in k for x in w),' '.join(k.get(x,'_') for x in w),hits['Latin'],sum(hits.values())))
        for lab in keys:
            for scope,names in [('fit',set(eligible)-set(held)),('other',held)]:
                cases=[r for r in totals if r[0]in names and r[1]in ('all',lab)and r[2]==d]
                summary.append((lab,d,scope,len(cases),sum(r[-2]>0 for r in cases),sum(r[-1]>0 for r in cases)))
    save('coverage.tsv','locus key direction size known mask latin latin_vulgata',totals)
    save('summary.tsv','key direction scope total latin latin_vulgata',summary)
def mixed():
    """Relax to either direction per row, retaining just one new shared type."""
    key=keys['K041760'];out=[]
    for n,w in rows.items():
        if 'shedy' not in w or (sum(x in key for x in w)<4 and n!='f78r.8'):continue
        assert 'dalkedy'not in w
        hits={d:[m['shedy'] for _,_,_,m in find(w,key,d)]for d in (1,-1)}
        combined=set(hits[1]+hits[-1])
        out.append((n,' '.join(w),' '.join(key.get(x,'?'if x=='shedy'else '_')for x in w),
                    *[''.join(sorted(set(hits[d]))) for d in (1,-1)],''.join(sorted(combined)),
                    hits[1].count('t'),hits[-1].count('t')))
    save('mixed.tsv','locus eva mask shedy_forward shedy_reverse shedy_either t_forward t_reverse',out)
    assert not set.intersection(*(set(r[5])for r in out))

if __name__=='__main__':verify();coverage();mixed()

def robust():
    # The ending of f84r.15 splits in IT. Retest both readings with the same key.
    out=[]
    for version in ('ZL','IT','ZL+'):
        w=read(version)['f84r.15'][1]
        assert read(version)['f78r.8'][1]==rows['f78r.8']
        values=set()
        for d in (1,-1):
            for book,p,hit,m in find(w,keys['K041760'],d):
                values.add(m['shedy'])
                out.append((version,'f84r.15',d,' '.join(w),m['shedy'],*book,p+1,hit[::d],*context(book,p,len(w))))
        assert values=={'c','m'}
    save('robust.tsv','version locus direction eva shedy collection source start source_letters first_word first_char last_word last_char context',out)

if __name__=='__main__':robust()
