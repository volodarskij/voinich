"""One controlled change at a time after the pages and protocol have been frozen."""
import csv,sys,json,copy
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'reader'))
from decode import decode,ABC,restore,torch
from corpus import write

def read(path):
    with (ROOT/path).open() as f:return {r['id']:r for r in csv.DictReader(f,delimiter='\t')}
def replace(w,i):
    a=ABC.index(w[i])
    b=(a^1) if (a^1)<len(ABC) else a-1
    assert a%2!=b%2
    return w[:i]+ABC[b]+w[i+1:]
def change(record,word=None):
    item=copy.deepcopy(record)
    i=word
    letter=0
    if i is None:
        i=next(n for n,v in enumerate(w for a in item['lines'] for w in a) if len(v)>1)
        letter=1
    row=item['lines'][i//10]
    v=row[i%10]
    row[i%10]=replace(v,letter)
    return item,i+1,letter+1

def main():
    net=restore('ZL',0).double().eval()
    other=restore('ZL',1).double().eval()
    truth=read('private/truth.tsv')
    public=read('public/pads.tsv')
    keys=list(public)
    pads={k:bytes.fromhex(v['pad']) for k,v in public.items()}
    altered={k:pads[keys[(i+1)%len(keys)]] for i,k in enumerate(keys)}
    assert len(set(pads.values()))==len(keys)
    checks=[]
    for i,line in enumerate((ROOT/'public/challenge.jsonl').read_text().splitlines()):
        page=json.loads(line)
        key=page['id']
        r=truth[key]
        for kind,num in [('wrong_pad',0),('different_net',0),('first',0),('eleventh',10),('late',100),('tail',290),('inside',None)]:
            if kind in ('wrong_pad','different_net'):p=page;word=letter=0
            else:p,word,letter=change(page,num)
            _,method,masked,got,depth=decode(other if kind=='different_net' else net,p,
                                               altered[key] if kind=='wrong_pad' else pads[key])
            result=method+('_pad' if masked else '')
            correct=int(bool(got) and got==r['message'] and result==r['method'])
            fake=int(bool(got) and got!=r['message'])
            checks.append(dict(id=key,method=r['method'],test=kind,word=word,letter=letter,
                         exact=correct,wrong=fake,abstain=int(not got),read_as=result,capacity=depth))
        if (i+1)%64==0:print(i+1,flush=True)
    records=[]
    for k,t in sorted({(x['method'],x['test']) for x in checks}):
        rr=[r for r in checks if (r['method'],r['test'])==(k,t)]
        records.append(dict(method=k,test=t,n=len(rr),**{name:sum(r[name] for r in rr) for name in ('exact','wrong','abstain')}))
    write(ROOT/'resilience_all.tsv',checks)
    write(ROOT/'resilience.tsv',records)
if __name__=='__main__':main()
