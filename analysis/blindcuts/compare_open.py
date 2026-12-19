"""Repeating the spacing measurement for the extra open model, and tabulating recurring examples."""
from assess import *
from validation import run as physical
from model import arrays,vocab

def spacing():
    scores=indexed('out/ZL_open')
    rows=[(page,key,pair,tag,pos,int(scores[key]['mask'][int(r['k'])-1]),values)
         for (page,key,pair,tag,pos,mask,values),r in zip(physical.observations(),physical.read('measurements.tsv'),strict=True)]
    res=[physical.contrast(rows,k,'mask',ref)[0] for k,ref in [('ink','pair'),('ink','line'),('ink45','pair'),('ink75','pair'),('box','pair')]]
    write(D/'out/spacing_open.tsv',res)

def split(ed):
    records=data(ed)
    words=Counter()
    for r in records:
        words.update(r['text'][i:j] for i,j in sorted(spans(r['g']!='-')))
    V=set(vocab(arrays(ed,'train'),512))
    targets=[w for w,n in words.most_common() if n>=30 and len(w)>1]
    result=[]
    for k in ['hidden','large','open','bpe','hybrid']:
        choices=defaultdict(Counter)
        for r in records:
            for i,j in sorted(spans(r['g']!='-')):
                w=r['text'][i:j]
                if w not in targets:continue
                cuts=[a-i for a in range(i+1,j) if r['m'][k][a-1]]
                choices[w][' '.join(w[u:v] for u,v in zip([0]+cuts,cuts+[len(w)]))]+=1
        for w in targets:
            c=choices[w]
            most,count=c.most_common(1)[0]
            result.append(dict(ed=ed,method=k,word=w,total=words[w],in512=int(w in V),
                        uncut=c[w],fragmented=words[w]-c[w],most=most,count=count))
    return result

if __name__=='__main__':
    spacing()
    write(D/'out/frequent.tsv',split('ZL')+split('IT'))
