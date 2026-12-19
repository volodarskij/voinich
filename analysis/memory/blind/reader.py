"""Predict a memory boundary with a prequential mixture. No generator or key imports."""
from pathlib import Path
import numpy as np
import csv,json
ROOT=Path(__file__).resolve().parent
SCALES=['line','paragraph','page','topic']
def read_pages(pages):
    y=[]
    g=[]
    for p,item in enumerate(pages):
        for a,para in enumerate(item['paragraphs']):
            for i,line in enumerate(para):
                for v in line:
                    g.append([item['topic'],p,a,i])
                    y.append(int(v))
    g=np.asarray(g)
    reset=(g[1:]!=g[:-1])
    grp=[np.r_[True,reset[:,:k].any(1)] for k in (4,3,2,1)]
    return np.array(y),grp
def loss(y,reset):
    i=np.arange(len(y))
    counts=np.vstack([np.zeros((1,4)),np.eye(4)[y].cumsum(0)])
    before=counts[i,y]
    p=(before+.5)/(i+2.)
    terms=[-np.log2(p).sum()]
    weights=np.array([[1.,4.,16.,64.,256.]])
    for mask in reset:
        j=np.maximum.accumulate(i*mask)
        f=before-counts[j,y]
        local=(f[:,None]+p[:,None]*weights)/((i-j)[:,None]+weights)
        logp=np.log(local).sum(0)
        terms.append((np.log(weights.size)-np.logaddexp.reduce(logp))/np.log(2.))
    return np.asarray(terms)
def main():
    rows=[]
    for line in (ROOT/'public/books.jsonl').read_text().splitlines():
        task=json.loads(line)
        y,reset=read_pages(task['pages'])
        terms=loss(y,reset)
        gain=terms[0]-terms[1:]
        pred=SCALES[gain.argmax()] if gain.max()>=3 else 'iid'
        rows.append([task['id'],pred,len(y),*gain.round(5)])
    for name in ['predictions','evidence']:
        with (ROOT/'public'/(name+'.tsv')).open('w') as stream:
            out=csv.writer(stream,delimiter='\t',lineterminator='\n')
            n=2 if name=='predictions' else 7
            out.writerow(['id','prediction','n',*SCALES][:n])
            out.writerows(row[:n] for row in rows)
    print(len(rows),sum(x[2] for x in rows))
if __name__=='__main__':main()
