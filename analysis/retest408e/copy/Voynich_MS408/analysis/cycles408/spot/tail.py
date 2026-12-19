"""Inspect the 89 unshown base hits. Add repeated references as reminders."""
from pick import *
def tail():
    v=sorted([r for r in rows('matches') if r['mode']=='base' and r['mirror']=='0'],key=key)
    q=next(r for r in rows('limits') if r['mode']=='base' and r['mirror']=='0')
    n=int(q['ge']);assert n==149
    selection=[]
    for i,r in enumerate(v[60:n],61):
        a,b,x,y=field(r);pg=int(r['page'])
        kind='D' if int(r['down']) else 'R'
        selection.append(([None,pg,0,kind,(a+x)/2,(b+y)/2,round((90 if kind=='D' else 0)-float(r['angle']),5),round(max(148,math.hypot(x-a,y-b)+89),5),a,b,x,y,0],['base',0,i,r['score'],pg,r['rank'],0]))
    # Known test cases, previously seen. No independent replication.
    cards=rows('cards');ranks=rows('ranks')
    for idx in [21,26,59,74,107,108,113,1,71,103,97]:
        r=next(r for r in ranks if int(r['id'])==idx)
        selection.append((list(cards[idx-1].values())[:-1]+[idx+100],list(r.values())[1:-1]+[idx+100]))
    random.Random(57309).shuffle(selection)
    more=[];extra=[]
    for i,(p,r) in enumerate(selection,1+len(cards)):
        more.append([i]+p[1:]);extra.append([i]+r)
    table('extra_cards',' '.join(cards[0]),more)
    table('extra_ranks',' '.join(ranks[0]),extra)
if __name__=='__main__':tail()

