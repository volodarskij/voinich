"""Post hoc selection accounting; evaluate the Sun and Moon exception."""
from pairing import *
import face as F
from face import coords,FACES
def six():
    return [''.join(str(int(i in k)) for i in range(12)) for k in combinations(range(12),6)]
def independent(z):
    return [orient(z,i,d) for i,d in product(V,(1,-1))]
def predicted(order,flip,swap):
    # Polarity undetermined: red masculine or red feminine. Determine
    # normal parity from the known position of Aries or the sex of Leo.
    k=order.index('S')
    return ''.join(str(int(((i-k)%2==0)^flip^(swap and x in 'SL'))) for i,x in enumerate(order))
def count():
    obs,paint=observations()
    cap=[(orient(home,o-1,d),m) for cat,o,d,code,m in patterns(7) if cat=='houses']
    ar=sorted(set(q[1] for q in cap))
    valid=[q for q,m in cap if m==obs];assert len(valid)==2
    print('labels',valid)
    tests=[];log=[]
    aligned=independent(obs)
    for mode in ['basic','swap','opposite','six']:
        def cols(order):
            if mode=='basic':return {predicted(order,k,False) for k in (False,True)}
            if mode=='swap':return {predicted(order,k,True) for k in (False,True)}
            if mode=='opposite':return {s for s in six() if s[order.index('S')]!=s[order.index('L')] and all(s[i]!=s[j] for i,j in pairs(order))}
            return {s for s in six() if all(s[i]!=s[j] for i,j in pairs(order))}
        pool={order:cols(order) for order in ORD}
        pairset={(m,c) for order,m in cap for c in pool[order]}
        true=[order for order in valid if paint in pool[order]]
        for query,success,total in [
            ('marks_fixed',sum((obs,c) in pairset for c in six()),924),
            ('colours_fixed',sum((q,paint) in pairset for q in ar),792),
            ('possible_houses',sum((q,paint) in pairset for q in ar),len(ar)),
            ('positions_only',sum((q,paint) in pairset for q in aligned),len(aligned)),
            ('both_free',len(pairset),792*924)]:
            tests.append([mode,len(true),query,success,total,success/total])
        for order in valid:
            for flip in (True,False):
                target=predicted(order,flip,mode=='swap')
                if mode not in ['basic','swap']:continue
                log.append([mode,order,int(flip),paint,target,' '.join(str(i+1) for i in V if target[i]!=paint[i])])
    table('selection','rule exact control matching total fraction',tests)
    table('colours','rule order inverse observed predicted exceptions',log)
    print(*[r[2:] for r in tests if r[0]=='swap'])
def spots():
    # Expanded disk, count red area instead of depending on one median
    # in a small window, which can miss a very thin shaded crescent.
    F.RGB=photo().transpose(2,0,1);out=[]
    d=np.arange(-65,66);u,v=np.meshgrid(d,d)
    mask=observations()[1]
    for i,(x,y) in enumerate(FACES,1):
        z=coords(i,x+u,y+v);delta=z[0]-z[1];delta-=np.median(delta)
        for a,b,r in product((-5,0,5),(-5,0,5),(24,28,32,35,40,45)):
            part=delta[np.hypot(u-a,v-b)<r]
            for t in (22,30,38):out.append([i,int(mask[i-1]),a,b,r,t,(part>t).mean(),int((part>t).mean()>=.05)])
    table('red_area','id expected x y r threshold fraction test',out)
    for n in (24,35):
        q=[z for z in out if (z[4]>=35)==(n==35)]
        print('area',n,sum(z[1]!=z[-1] for z in q),len(q),min(z[-2] for z in q if z[1]),max(z[-2] for z in q if not z[1]))
def main():count();spots()
if __name__=='__main__':main()
