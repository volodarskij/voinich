from source import *
pairs=[('rows/right',url('f75v','2130,315,495,450')),('rows/dd',url('f11v','400,2250,1510,270')),('rows/f66',url('f66r','180,263,500,2450')),('rows/f18v',url('f18v','full','!1450,1450')),('rows/target',url('f18v','0,840,2750,540'))]
fetch(pairs,'rows/urls.tsv')
P=[('f4r',1680,3030),('f50r',1078,1480),('f28v',2040,1640)]
M=[]
for p,x,y in P:
 v=p[:-1]+('r' if p[-1]=='v' else 'v')
 print(p,v,[(fol(s)['width'],fol(s)['height']) for s in (p,v)])
 for s in (p,v):
    a=x if s==p else fol(s)['width']-x
    M.append(('mirror/'+s,url(s,f'{max(0,a-620)},{y-610},1240,1220')))
 M.append(('refs/'+v,url(v,'full','!1450,1450')))
fetch(M,'mirror/urls.tsv')
fetch([('mirror/f51r',url('f51r','450,870,1240,1220')),('mirror/f49v',url('f49v','1370,880,1240,1220'))],'mirror/other.tsv')
fetch([('mirror/'+a,url(b,c+',480,248')) for a,b,c in [('flower','f50r','838,1356'),('line13','f51r','789,1365'),('line14','f51r','788,1366'),('blue','f50v','1754,1366'),('green','f49v','1755,1353')]],'mirror/details.tsv')
fetch([('mirror/'+a+'-ink',url(a,c)) for a,c in [('f4r','1550,2880,260,300'),('f4v','920,2910,260,300'),('f28v','1910,1530,260,220'),('f28r','715,1530,260,220')]],'mirror/ink.tsv')
