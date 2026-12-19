"""Read the pinned public LatInfLexi release. Use only its CSV data."""
from pathlib import Path
import csv,zipfile,io,unicodedata,re,hashlib
from collections import Counter,defaultdict
L=Path(__file__).resolve().parent
LEXZIP=L/'LatInfLexi-v2.0.1.zip'
def norm(w):
    return ''.join(t for t in unicodedata.normalize('NFKD',w.lower()) if not unicodedata.combining(t)).replace('v','u').replace('j','i').replace('w','uu')
def data():
    assert hashlib.md5(LEXZIP.read_bytes()).hexdigest()=='cceaa7be7d06ffb25bfa18cabfa1414d'
    with zipfile.ZipFile(LEXZIP) as archive:
        path=next(p for p in archive.namelist() if p.endswith('/LatInfLexi-forms.csv'))
        with io.TextIOWrapper(archive.open(path),encoding='utf-8') as stream:
            r=csv.reader(stream)
            fields=next(r)
            assert fields[1:4]==['lexeme','cell','orth_form']
            assert fields[5]=='frequency' and fields[8]=='frequency_MediumAeuum'
            for v in r:
                w=norm(v[3])
                yield v[1],v[2],w,int(v[5] or 0),int(v[8] or 0),v[-1]
def write(name,header,rows):
    with (L/name).open('w',encoding='utf8',newline='') as f:
        csv.writer(f,delimiter='\t',lineterminator='\n').writerows([header.split(),*rows])
def collect():
    freq=Counter();med=Counter();words=defaultdict(set);bad=Counter();n=0;dup=0
    for lemma,cell,w,f,m,pos in data():
        n+=1
        if not re.fullmatch('[a-z]+',w):
            bad[w]+=1
            continue
        if w in freq and (f!=freq[w] or m!=med[w]):dup+=1
        freq[w]=max(freq[w],f)
        med[w]=max(med[w],m)
        if pos=='verb':words[lemma].add(w)
    print('data rows',n,'discarded',sum(bad.values()),bad.most_common(5),'conflicting frequency comparisons',dup)
    print('forms',len(freq),'freq>0',sum(v>0 for v in freq.values()),'med>0',sum(v>0 for v in med.values()),'verbs',len(words))
    return freq,med,words
if __name__=='__main__':
    f,m,v=collect()
    for w in ['habeo','uideo','teneo','uidebat','dicant','habebant','daret','tenea','teneat','haberentur','daat','timentur','uideba','iudicaat','ret']:
        print(w,f.get(w),m.get(w))
    print(Counter(len(s) for s in v.values()).most_common(10))
