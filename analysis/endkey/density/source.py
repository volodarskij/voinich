"""Read saved historical samples locally, without editing their source directories."""
import csv,sys,gzip,json, re,unicodedata,html,zipfile
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
B=Path(__file__).resolve().parent
A=B.parents[1]
sys.path.insert(0,str(A/'sixprobe'))
from grid import check, LEX, load
sys.path.insert(0,str(A/'plain62'))
from psalms import titles
def write(name,header,rows):
    with (B/name).open('w',encoding='utf-8',newline='') as stream:
        writer=csv.writer(stream,delimiter='\t',lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)
def original():
    return [w for p in json.loads((LEX / check.P).read_text()) for w in check.flat(check.rows(p))]
def normalize(s):
    return re.findall('[a-z]+',check.normalize(s.replace('æ','ae').replace('œ','oe')))
def books():
    bank,_=load()
    for title,b in bank.items():yield 'Latin',title,b
    folder=A/'plain62'/'source'
    for title,url in titles():
        raw=(folder/(title+'.html')).read_text()
        x=raw.split('id="mw-content-text"')[1].split('<!--')[0]
        paragraphs=re.findall('<p(?: [^>]*)?>(.*?)</p>',x,re.S)
        s=html.unescape(re.sub('<[^>]+>',' ',' '.join(paragraphs))).lower()
        yield 'Vulgate',title,normalize(s)
    t=(A.parent/'data/ref/italian.txt').read_text()
    t=t[t.index('Nel mezzo del cammin'):t.index('*** END OF')]
    t=re.sub(r'(?im)^[ \t]*(?:canto [ivxlc]+\.?|purgatorio|paradiso)[ \t]*$','',t)
    yield 'Italian','Dante',re.findall('[a-z]+',''.join(c for c in unicodedata.normalize('NFKD',t.lower()) if not unicodedata.combining(c)))
    with zipfile.ZipFile(folder/'hebwlc_vpl.zip') as archive:
        lines=archive.read('hebwlc_vpl.txt').decode('utf8').splitlines()
    heb=defaultdict(list)
    for line in lines:
        label,v,s=line.split(' ',2)
        s=''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c))
        heb[label].extend(re.findall('[א-ת]+',s.translate(str.maketrans('ךםןףץ','כמנפצ'))))
    for title,b in heb.items():yield 'Hebrew',title,b
    co=defaultdict(list)
    with gzip.open(A/'stage35/history/rows.jsonl.gz','rt',encoding='utf8') as f:
        for line in f:
            ms,no,page,loc,words=json.loads(line)
            for w in words:
                if w[0] and w[1]:
                    co['CoReMA-full',ms].append(w[0])
                    co['CoReMA-short',ms].append(w[1])
    for (group,title),b in co.items():yield group,title,b
def latin(extra=True):
    counts=Counter()
    for g,t,b in books():
        if g=='Latin' or g=='Vulgate' and extra:counts.update(b)
        if g=='Italian':break
    if extra:counts.update(normalize((A.parent/'data/ref/latin.txt').read_text()))
    return counts
def lists():
    data=defaultdict(list)
    hashes=[]
    for group,title,b in books():
        hashes.append([group,title,len(b),sha256(' '.join(b).encode()).hexdigest()])
        data[group].extend(b)
    write('sources.tsv','group text tokens sha256',hashes)
    return data
