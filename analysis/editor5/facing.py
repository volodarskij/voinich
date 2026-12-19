"""Post hoc comparison of present openings, without estimating a date of binding.

Use consecutive v/r numbers and Explorer order, distinct bifolia, no panels.
For each direction exclude the entire query bifolium. Report both the absolute
rank and the number of eligible controls. The pair is the unit of description.
"""
from neighbors import features
from sources import fol, pages, write, OUT
import numpy as np
import re
def table(ps, matrices):
    order=pages()
    pos={p:i for i,p in enumerate(ps)}
    ff=[fol(p) for p in ps]
    ranks={}
    for k in ('mean','adjusted','paper','high','short','units','pairs','n_words'):
        for i in range(len(ps)):
            near=[j for j in np.argsort(matrices[k][i],kind='stable') if ff[j]['bifolio']!=ff[i]['bifolio']]
            ranks[k,i]={j:r for r,j in enumerate(near,1)}
    for p,q in zip(order,order[1:]):
        if not re.fullmatch(r'f[0-9]+v',p) or q!='f'+str(int(p[1:-1])+1)+'r':continue
        if p not in pos or q not in pos:continue
        i,j=pos[p],pos[q]
        left,right=ff[i],ff[j]
        if left['bifolio']==right['bifolio'] or right['order']!=left['order']+1:continue
        r=dict(left=p,right=q,left_hand=left['hand'],right_hand=right['hand'],
            same_hand=int(left['hand']==right['hand']),same_quire=int(left['quire']==right['quire']),
            left_sheet=left['bifolio'],right_sheet=right['bifolio'],
            n_lr=len(ranks['mean',i]),n_rl=len(ranks['mean',j]))
        for k in ('mean','adjusted','paper','high','short','units','pairs','n_words'):
            r[k+'_lr']=ranks[k,i][j];r[k+'_rl']=ranks[k,j][i]
            r[k+'_distance']=round(float(matrices[k][i,j]),6)
        yield r
def run():
    write(OUT/'facing.tsv',table(*features()))
if __name__=='__main__':run()
