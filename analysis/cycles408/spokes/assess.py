"""Review of every out-of-list maximum in the two wide settings."""
from chart import *
# rank in the saved scan, manually viewed in 95-pixel wide windows.
review={21:{33:'S62',59:'tip',61:'dot',65:'dot',72:'border',74:'tip',79:'border',83:'dot',84:'letter',85:'dot',86:'dot',87:'tip',88:'tip',90:'border',91:'dot',92:'dot',93:'tip',95:'dot',97:'letter',99:'dot',102:'dot',103:'dot',104:'border',105:'large',106:'dot',107:'tip',108:'border',109:'border',110:'large',111:'tip',112:'border',113:'dot',114:'dot',115:'dot'},
        28:{60:'tip',69:'border',73:'dot',78:'tip',81:'dot',86:'dot',87:'border',89:'letter',90:'border',91:'border',92:'dot',94:'tip',95:'tip',97:'tip',98:'dot',99:'border',100:'tip',101:'tip'}}
def run():
    ans=[];sel=[]
    for r in read(HERE/'centres.tsv'):
        k,j=int(r['radius']),int(r['order'])
        if k not in review:continue
        if float(r['score'])<({28:.50,21:.55}[k]):continue
        if r['status']!='other':continue
        verdict=review[k][j]
        x,y=int(r['x']),int(r['y'])
        ans.append([k,j,r['score'],x,y,verdict])
        sel.append((k,j))
    assert set(sel)==set((k,j) for k in review for j in review[k])
    table('checked','radius rank score x y reading',ans)
    print(len(ans),Counter(r[-1] for r in ans))
if __name__=='__main__':run()
