from material import *
target=B/'excerpts'
target.mkdir(exist_ok=True)
regions={'doldam':('f99v',2100,1530,590,1050),'okeeoraiin-label':('f102v2',1390,1970,480,340),'okeeoraiin-line':('f102v2',1980,2800,710,330),
'otoldy-1':('f89r1',3550,80,1350,950),'otoldy-2':('f99v',530,60,580,680),
'otoldy-3':('f99r',1540,260,970,590),'otoldy-herb1':('f57r',0,0,0,0),'otoldy-herb2':('f44r',0,0,0,0),
'okeody':('f102v1',470,10,1040,1100)}
def grab(item):
 name,(p,x,y,w,h)=item;u=data(p)['service']
 u+='/'+(f'{x},{y},{w},{h}/full' if w else 'full/!900,1000')+'/0/default.jpg'
 f=target/(name+'.jpg')
 if not f.exists():subprocess.run(['curl','-fsSL','--max-time','80','--retry','3',u,'-o',str(f)],check=True)
 return [name,p,u]
with concurrent.futures.ThreadPoolExecutor(4) as pool:
 refs=list(pool.map(grab,regions.items()))
with (target/'urls.tsv').open('w') as f:
 print('frame','folio','Yale_IIIF',sep='\t',file=f)
 for t in refs:print(*t,sep='\t',file=f)
