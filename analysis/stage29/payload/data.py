from pathlib import Path
import re,random, hashlib
from collections import Counter
from itertools import combinations
root=Path(__file__).resolve().parent
files={'ZL':root/'../../../data/ZL3b-n.txt','IT':root/'../../stage27/IT2a-n.txt','LAT':root/'../../../data/ref/latin.txt'}
def rand(s):
    return random.Random(int(hashlib.sha256(('payload_2901'+str(s)).encode()).hexdigest(),16))
def records(db):
    if db=='LAT':
        words=re.findall('[a-z]+',files[db].read_text().lower())
        for i in range(0,len(words)-11,12):
            yield str(i//1800+1), 'Lat', str(i), words[i:i+12]
        return
    for line in files[db].read_text().splitlines():
        if line.startswith('<f') and '$Q=' in line:
            hdr=dict(re.findall(r'\$(\w)=([^ >]+)',line))
        m=re.match(r'^<(f[^,]+),.P0>\s+(.+)',line)
        if not m or hdr.get('L') not in ('A','B'): continue
        lineid,txt=m.groups()
        txt=re.sub(r'<![^>]*>|<[%$]>','',txt)
        for j,part in enumerate(txt.split('<->')):
            words=[w if re.fullmatch('[a-z]+',w) else '*' for w in part.strip('.').split('.')]
            if len(words)>=4:
                yield hdr['Q'],hdr['L'],lineid+'_'+str(j),words
def pairs(w):
    c=Counter(w)
    valid=[i for i in range(1,len(w)-1) if c[w[i]]==1 and '*' not in w[i-1:i+2]]
    p=list(combinations(valid,2))
    e=[(i,j) for i,j in p if (w[i][0],w[i][-1])==(w[j][0],w[j][-1])]
    s=[(i,j) for i,j in e if len(w[i])==len(w[j])]
    return p,e,s
if __name__=='__main__':
    for db in files:
        lines=list(records(db));print(db,len(lines),Counter(q for q,l,lineid,w in lines))
        print([sum(bool(pairs(w)[t]) for q,l,lineid,w in lines) for t in range(3)])
