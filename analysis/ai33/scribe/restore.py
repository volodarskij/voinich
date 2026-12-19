"""Compare two masked beginnings using earlier, dissimilar words. No neural dependencies."""
import argparse
from collections import Counter
import json
from prepare import read,hide,near,CHOICES

def compare(positions,forms,edition='ZL',task=1):
    a,b=(hide(w,task) for w in forms)
    if a is None or b is None or a[0]!=b[0] or a[1]==b[1]:
        raise ValueError('Нужны два разных допустимых варианта одного шаблона.')
    s,y=a
    v=b[1]
    result=[]
    records=read(edition)
    for position in positions:
        line,word=position.rsplit('.w',1)
        page=line.split('.')[0]
        history=Counter()
        for r in records:
            if r.p!=page or r.kind!='P0':continue
            if r.name==line:
                if not 1<=int(word)<=len(r.words):raise ValueError('Нет такого места '+position)
                break
            for w in r.words:
                u=hide(w,task)
                if u and u[0]!=s and not near(s,u[0]):history[u[1]]+=1
        else:raise ValueError('Нет строки '+line)
        result.append((history[y],history[v],history.total()))
    (n,m,l),(x,z,r)=result
    cross=(n+1)*(z+1)-(m+1)*(x+1)
    decision=None if not cross or min(l,r)<8 else list(forms if cross>0 else forms[::-1])
    return dict(edition=edition,positions=positions,mask=s,forms=forms,
                counts_and_total=result,assignment=decision)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('positions',nargs=2)
    p.add_argument('forms',nargs=2)
    p.add_argument('--edition',choices=['ZL','IT'],default='ZL')
    p.add_argument('--kt',action='store_true')
    a=p.parse_args()
    print(json.dumps(compare(a.positions,a.forms,a.edition,int(not a.kt)),ensure_ascii=False))
