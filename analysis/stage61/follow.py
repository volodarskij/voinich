"""Audit the only near matches and what a fixed key predicts outside them."""
import csv
from collections import Counter,defaultdict
from corpus61 import book,stream,historic,OUT,save
from identify import forecast

def rows(path):
    with (OUT/path).open() as f:
        return list(csv.DictReader(f,delimiter='\t'))

def follow():
    lib=historic()
    detailed=[]; results=[]
    for r in rows('hits_historic_IT.tsv'):
        words,loc=stream(book(r['v'])[r['page']])
        text=lib[r['source']]
        a,b=int(r['i']),int(r['start'])
        q=words[a:a+64]; truth=text[b:b+64]
        _,_,key=forecast(q,truth,64)
        left=right=hl=hr=0
        for d in range(-32,96):
            if not (0<=a+d<len(words) and 0<=b+d<len(text)):continue
            w=words[a+d]; latin=text[b+d]; pred=key.get(w,'')
            area='before' if d<0 else 'fit' if d<64 else 'after'
            if area=='fit' and q.count(w)<2:continue
            if not pred:continue
            if d<0:left+=1;hl+=pred==latin
            if d>=64:right+=1;hr+=pred==latin
            detailed.append(dict(window=r['locus'],area=area,locus=loc[a+d],offset=d,group=w,reading=pred,actual=latin,hit=int(pred==latin)))
        results.append(dict(locus=r['locus'],word0=b,source=r['source'],before_n=left,before_hit=hl,after_n=right,after_hit=hr))
    save('celsus.tsv',detailed)
    save('continuation.tsv',results)
    for version in ('ZL','IT','ZL+'):
        hits=[r for r in rows('hits_ref_'+version+'.tsv') if int(r['errors'])==0]
        print(version,len(hits),Counter(r['source'] for r in hits),min(int(r['start']) for r in hits),max(int(r['start']) for r in hits))
    print(results)
if __name__=='__main__':follow()
