"""Can a single word/letter codebook predict the other attested phrases?"""
from collections import defaultdict, Counter
from pathlib import Path
import json,re,sys,gzip,operator
from itertools import groupby
from hashlib import sha256
from chains import table, BASE, read
sys.path.insert(0,str(BASE.parent/'plain62'))
try:
    from anagram import west, hebrew
    from psalms import titles
finally:
    sys.path.remove(str(BASE.parent/'plain62'))

WORDS='ol shedy qokedy qokeedy chedy'.split()
KEY=dict(zip(WORDS,'ABCDE'))
MODES='ZL IT ZL+'.split()


def witness():
    data={mode:read(mode) for mode in MODES}
    obs=defaultdict(lambda:defaultdict(dict))
    for mode,lines in data.items():
        for name,(kind,words) in lines.items():
            if not kind.startswith('P'):continue
            s=''.join(KEY.get(w,'.') for w in words)
            if name=='f84r.22':
                assert s[3:9]=='ABCDDE'
                continue
            for n in range(2,6):
                for i in range(len(s)-n+1):
                    k=s[i:i+n]
                    if '.' not in k:obs[k][name].setdefault(mode,[]).append(i+1)
    stable={k:sorted(a for a,ed in records.items() if len(ed)==3) for k,records in obs.items()}
    stable={k:v for k,v in stable.items() if v}
    table('contexts.tsv','length code text line ZL IT ZL_joined',
          ((len(k),k,' '.join(WORDS[ord(c)-65] for c in k),a,
            *[','.join(map(str,obs[k][a][ed])) for ed in MODES])
           for k in sorted(stable,key=lambda x:(len(x),x)) for a in stable[k]))
    def pages(key):return len({re.match(r'f(?:\d+|Ros)',a)[0] for a in stable[key]})
    tests={n:sorted(k for k in stable if len(k)==n) for n in range(2,6)}
    return {'pairs':tests[2],'core3':[k for k in tests[3] if pages(k)>=2],
            'triples': tests[3],'fives':tests[5],
            'fours_no_gap':[v for v in tests[4] if v!='CCCC'],'fours':tests[4]}


def bank(clean=False):
    vul={k for k,url in titles()}
    for k,items in west().items():
        label='Dante' if k=='Dante' else 'Vulgata' if k in vul else 'Latin'
        yield label,k,items
    for k,items in hebrew().items():
        if clean:
            items=[t for t in items if t not in ('פ','ס')]
        yield 'Hebrew',k,items
    recipes=defaultdict(list)
    with gzip.open(BASE.parent/'stage35/history/rows.jsonl.gz','rt',encoding='utf8') as f:
        for line in f:
            ms,no,page,loc,words=json.loads(line)
            recipes[ms].extend(w[0] or '#' for w in words)
    for ms,items in recipes.items():
        yield 'CoReMA',ms,items


def prepare(clean=False):
    records=list(bank(clean))
    table(('clean_' if clean else '')+'sources.tsv','collection source words normalized_sha256',
          ((cat,k,len(words)-words.count('#'),sha256(' '.join(words).encode()).hexdigest()) for cat,k,words in records))
    return records


def parts(records,unit):
    for cat,k,words in records:
        start=1
        for ok,ch in groupby(words,lambda x:x!='#'):
            w=list(ch)
            if ok:
                yield cat,k,start,tuple(w) if unit=='word' else ''.join(w)
            start+=len(w)


def six(records,unit):
    # Count forward and reverse searches separately. Only equality DD needed here.
    cand={1:{},-1:{}}
    occ=Counter()
    counts=Counter()
    for cat,k,first,x in parts(records,unit):
        counts[cat]+=max(0,len(x)-5)
        for i in range(len(x)-5):
            for direction,j in ((1,3),(-1,1)):
                if x[i+j]!=x[i+j+1]:continue
                a,b,c,d,_,e=x[i:i+6][::direction]
                mapping=(a,b,c,d,e)
                cand[direction].setdefault(mapping,(cat,k,first,i+1))
                occ[direction,cat]+=1
    return cand,occ,counts


def collect(records,unit,candidates):
    # For longer strings store only shapes that could be required by some candidate.
    alphabet=set(c for keys in candidates.values() for k in keys for c in k)
    needed=set()
    for direct, keys in candidates.items():
        for a,b,c,d,e in keys:
            for t in ((b,c,d,c,e),(d,d,c,c,d),(a,b,c,c),(a,b,c,d),(b,c,d,c),
                      (c,d,c,e),(d,c,c,d),(d,d,c,c),(c,c,c,c)):
                needed.add(t[::direct])
    seen=set()
    for cat,k,first,x in parts(records,unit):
        for i in range(len(x)-1):
            if x[i] not in alphabet or x[i+1] not in alphabet:continue
            seen.add((x[i],x[i+1]))
            if i+2>=len(x) or x[i+2] not in alphabet:continue
            t=(x[i],x[i+1],x[i+2])
            seen.add(t)
            if i+3<len(x):
                four=t+(x[i+3],)
                if four in needed:seen.add(four)
                if i+4<len(x):
                    five=four+(x[i+4],)
                    if five in needed:seen.add(five)
    return seen


def test(records,unit,spec,synthetic=False,prefix=''):
    cand,occ,counts=six(records,unit)
    if not synthetic:
        print(unit,'candidate counts',list(map(len,cand.values())),counts,occ,flush=True)
        table(prefix+unit+'_coverage.tsv','collection windows forward_DD reverse_DD',
              ((cat,n,occ[1,cat],occ[-1,cat]) for cat,n in counts.items()))
    seen=collect(records,unit,cand)
    rows=[];examples=[]
    for direction,keys in cand.items():
        testers={name:[operator.itemgetter(*(ord(c)-65 for c in pat[::direction])) for pat in ps]
                 for name,ps in spec.items()}
        stat=defaultdict(Counter)
        best={}
        for key,start in keys.items():
            a,b,c,d,e=key
            distinct=len(set(key))
            failed={name:[k for k,fn in zip(spec[name],checks) if fn(key) not in seen] for name,checks in testers.items()}
            ok={name:int(not lost) for name,lost in failed.items()}
            ok['both5_pairs']=ok['fives']*ok['pairs']
            ok['all_except_CCCC']=ok['both5_pairs']*ok['triples']*ok['fours_no_gap']
            ok['all']=ok['all_except_CCCC']*ok['fours']
            ok['alt5']=int('BCDCE' not in failed['fives'])
            ok['DDCCD']=int('DDCCD' not in failed['fives'])
            for kind in ['any']+(['five'] if distinct==5 else ['CD_only'] if distinct==4 and c==d else []):
                stat[kind].update(total=1,**ok)
                for metric in ('pairs','triples','all'):
                    lack=failed[metric] if metric!='all' else [s for name in ['pairs','triples','fours','fives'] for s in failed[name]]
                    if (kind,metric) not in best or len(lack)<best[kind,metric][0]:
                        best[kind,metric]=(len(lack),key,start,lack)
        for kind in ('five','CD_only','any'):
            r=stat[kind]
            rows.append([unit,direction,kind,*[r[m] for m in METRICS]])
            if not synthetic:print(rows[-1],flush=True)
        for (kind,metric),(miss,key,start,lack) in best.items():
            examples.append([unit,direction,kind,metric,*start,*key,miss,' '.join(lack)])
    if synthetic:
        assert any(row[1:3]==[1,'five'] and row[-1]>=1 for row in rows)
        assert any(row[1:3]==[-1,'five'] and row[-1]>=1 for row in rows)
    return rows,examples


METRICS='total pairs core3 triples alt5 DDCCD fives both5_pairs fours_no_gap fours all_except_CCCC all'.split()


def main(unit,clean=False):
    spec=witness()
    assert spec['fives']==['BCDCE','DDCCD']
    assert set(spec['fours'])=={'ABCC','ABCD','BCDC','CCCC','CDCE','DCCD','DDCC'}
    print(spec,flush=True)
    fake=['ABCDDE']+sum([spec[name] for name in ('pairs','triples','fours','fives')],[])
    toy=[('test',str(i),list(s.translate(str.maketrans('ABCDE','zhxlo'))[::dr])) for i,s in enumerate(fake) for dr in (1,-1)]
    test(toy,unit,spec,True)
    prefix='clean_' if clean else ''
    records=prepare(clean)
    result,examples=test(records,unit,spec,prefix=prefix)
    table(prefix+unit+'_keys.tsv','unit direction kind '+' '.join(METRICS),result)
    table(prefix+unit+'_examples.tsv','unit direction kind goal group book run_word_start unit_start A B C D E missed missing',examples)


if __name__=='__main__':
    for clean in (False,True):
        for u in sys.argv[1:] or ['word','letter']:main(u,clean)
