from source import *
import random,hashlib
T=B/'glyph'
F=[('glyph/f116v',url('f116v','430,370,1390,380')),('glyph/f104r',url('f104r','640,1940,1010,190')),('glyph/f66r',url('f66r','130,3090,890,210')),('glyph/f114v',url('f114v','1180,1470,870,190'))]
fetch(F,'glyph/parts.tsv')
R=[]
for p in ('f116r','f104r','f114v','f66r','f17r','f1r'):
 d=fol(p)
 seen=set()
 for k,g,box,qual,*t in d['glyphs']:
    if k in seen:continue
    seen.add(k)
    w=d['words'][k]
    if not (w[3] in ('or','ar') and g==w[3][0] and qual=='T1' and box and not w[0].startswith('f104r.28.')):continue
    a,b,c,e=box
    R.append((p,w[0],g,(a+c)//2,(b+e)//2))
for p,x,y,k in [('f116v',654,586,'?'),('f116v',697,580,'o'),('f104r',968,2052,'a'),('f104r',1022,2053,'o'),('f116v',932,397,'-'),('f116v',1082,462,'-'),('f116v',1014,561,'-'),('f116v',1628,543,'-')]:
 R.append((p,'exam'+str(x),k,x,y))
L=[]
random.Random(34348).shuffle(R)
for i,(p,key,g,x,y) in enumerate(R):
 label='%02d'%(i+1)
 link=url(p,f'{x-24},{y-24},48,48')
 L.append(dict(card=label,locus=key,p=p,g=g,x=x,y=y,url=link))
write(T/'key.tsv',L)
print(len(L),Counter(l['g'] for l in L))
fetch([('glyph/blind/'+l['card'],l['url']) for l in L],'glyph/tiles.tsv')
