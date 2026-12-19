"""Common input archive. Read stage 61 with writes disabled."""
import sys,re,html,unicodedata,csv,json,hashlib
from pathlib import Path
from unittest.mock import patch
from psalms import titles
D=Path(__file__).resolve().parent
OUT=D/'out'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(D.parent/'stage61'))
import corpus61 as old,stream
def write(name,rows,labels=None):
    rows=list(rows)
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        if labels:w.writerow(labels.split())
        w.writerows(rows)
def sources():
    with patch.object(old,'save'):
        lib=stream.source_data()
    log=[]
    for name,url in titles():
        path=D/'source'/(name+'.html')
        raw=path.read_text()
        x=raw.split('id="mw-content-text"')[1].split('<!--')[0]
        paragraphs=re.findall('<p(?: [^>]*)?>(.*?)</p>',x,re.S)
        s=html.unescape(re.sub('<[^>]+>',' ',' '.join(paragraphs))).lower()
        s=s.replace('æ','ae').replace('œ','oe').replace('v','u').replace('j','i')
        text=re.sub('[^a-z]','',unicodedata.normalize('NFKD',s))
        assert len(text)>8000 and 'recensere' not in text
        lib[name]=text
        rev=re.search('"wgRevisionId":(\\d+)',raw)[1]
        log.append((name,url,rev,len(text),old.digest(path)))
    write('vulgate.tsv',log,'name url revision letters sha256')
    return lib
if __name__=='__main__':
    data=sources();print(len(data),sum(map(len,data.values())))
