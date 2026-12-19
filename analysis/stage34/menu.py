from source import *
import random
def menu():
 D=fol('f17r');rows=[]
 for d in load(B/'end/tie.tsv'):
    i=int(d['i']);w=D['words'][i]
    if w[3][-1] not in 'lmrngs': continue
    g=[g for g in D['glyphs'] if g[0]==i][-1]
    x,y,X,Y=g[2]
    u=round(int(d['u'])+1.86*((x+X)/2-int(d['x0'])))
    v=round(int(d['v'])+1.86*((y+Y)/2-int(d['y0'])))
    rows.append([w[0],w[3][-1],(w[4] or '-')[-1],u,v,g[3]])
 rows.extend([['A','?','?',2928,1105,'hand'],['B','?','?',3056,1117,'hand']])
 random.Random(57017).shuffle(rows)
 write(B/'end/key.tsv',[dict(id='%02d'%(j+1),loc=l,a=a,b=b,u=u,v=v,kind=t) for j,(l,a,b,u,v,t) in enumerate(rows)])
if __name__=='__main__':menu()
