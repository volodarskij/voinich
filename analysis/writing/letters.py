"""Paired examples, for inspection only. k and iin from Timm's coordinates, f from Explorer T1.
Each image gives the surrounding context. No rotations or intensity normalizations.
"""
from extract import *
from zipfile import ZipFile
from transfer import archive
source=Path(sys.argv[1])
z=archive(source)
ps={p['panel']:p for p in readtab('panels.tsv')}
ts={t['annotation']:t for t in readtab('timm.tsv')}
ls=[]
for i,pair in enumerate([('f47r','139 140 135 136','f2r.8.w6 f8r.4.w7'),('f26r','870 871 862 863','f26r.1.w4 f26r.1.w8'),('f58r','1306 1307 1299 1300','f58r.1.w2 f58r.1.w3'),('f67r1','1168 1184 1161 1162','f67r2.72.w6 f67r2.24.w2'),('f66r','511 512 492 493','f66r.50.w5 f48v.1.w3')],1):
 for j,key in enumerate(pair[1].split()+pair[2].split()):
  if key.isdigit():
   t=ts[key];panel=pair[0];glyph=t['glyph'];base='TA'
   x,y,w,h=[int(t[k]) for k in ['x','y','width','height']]
   assert ps[panel]['oids']==t['oid'] and ps[panel]['hand']==str(i)
  else:
   panel=key.split('.')[0];glyph='f';base='VG'
   d=json.loads(z.read('data/v1/folio/'+panel+'.json'))
   loc=[g for g in d['glyphs'] if g[1]=='f' and d['words'][g[0]][0]==key and g[3]=='T1'][0]
   x,y,x1,y1=loc[2];w=x1-x;h=y1-y
  ls.append(dict(id='H%d%s%s'%(i,glyph,j%2+1),hand=i,panel=panel,glyph=glyph,ref=base,locator=key,x=x,y=y,w=w,h=h,oid=ps[panel]['oids']))
out=[]
for d in ls:
 x=d['x']+d['w']//2-86
 y=d['y']+d['h']//2-79
 geom=f'{x},{y},172,158'
 url=f"https://collections.library.yale.edu/iiif/2/{d['oid']}/{geom}/full/0/default.jpg"
 img="yletter_"+d["id"]+".jpg"
 d.update(image=img,roi=url,geometry=geom,refs="Y3 D22 "+("TA" if d["ref"]=="TA" else "VG VA VL"))
 out.append(dict(filename=img,url=url))
write('letters.tsv',ls)
if all((source/a['filename']).exists() for a in out):
 write('letter_images.tsv',[dict(**q,sha256=sha256((source/q['filename']).read_bytes()).hexdigest()) for q in out])
print(len(ls),"regions")
