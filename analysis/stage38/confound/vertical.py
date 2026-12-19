"""Exploratory extension after the main tests. Keep each slot in its vertical third."""
import sys
sys.dont_write_bytecode=True
from randomize import *
def main():
    loc={row[0]:min(2,int(1.5*(row[3][1]+row[3][3])/tm.fol(p)['height']))
         for p in tm.ids for row in tm.fol(p)['lines']if row[1]=='P'}
    report=[]
    for join in (False,True):
        rows=slots(join)
        for t in rows:t['group']+=(loc[t['name']],)
        y=[tm.labels('heads',j)for j in range(2)]
        source=np.array([r['i']for r in rows])
        score=evaluate(source,rows,y)
        groups,possible,expected=part(rows,'slots')
        rng=np.random.default_rng(383097)
        vals=[score(source[None,:])]
        for _ in range(100):
            vals.append(score(random_pages(source,groups,rng,50)))
        v=np.vstack(vals)
        keep=np.array([bool(t['word'])for t in rows])
        for j in range(2):
            report.append(summarize(v[:,j],book='join' if join else 'ZL',judge=j,
                can_move=possible[keep].sum(),share=round(expected[keep].mean(),5)))
    tm.write(C/'vertical.tsv',report)
if __name__=='__main__':main()
