"""Role-matched swaps within line, page, or similar pages."""
import random,sys
from collections import defaultdict
from corpus import pages,ROOT,actual,write,save
from engine.mix import role
def run(ed):
    ps=pages(ed)
    stats=[]
    for kind in ['row','sheet','group']:
        slots=defaultdict(list)
        for p in ps:
            for j,line in enumerate(p['lines']):
                key={'row':line['id'],'sheet':p['id'],'group':tuple(p[k] for k in ('q','lang','ill','hand'))}[kind]
                for i,w in enumerate(line['words']):
                    if w:slots[key,role(line,i)].append((p['id'],j,i,w))
        for s in range(6):
            rng=random.Random(4792+s)
            book=actual(ps)
            n=diff=moved=0
            for values in slots.values():
                perm=values[:]
                rng.shuffle(perm)
                for (p,j,i,w),(other,_,_,v) in zip(values,perm):
                    book[p][j][i]=v
                    n+=1
                    diff+=w!=v
                    moved+=p!=other
            stats.append(dict(ed=ed,model=kind,seed=s,n=n,replaced=diff,other_page=moved))
            save(ed,kind,s,book)
    write(ROOT/'probes'/ed/'controls.tsv',stats)
if __name__=='__main__':
    for e in ['ZL','IT']:
        (ROOT/'probes'/e).mkdir(exist_ok=True,parents=True)
        run(e)
