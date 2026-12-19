from prepare import *
from PIL import Image
if __name__=='__main__':
 z=zipfile.ZipFile(P.parent/'stage30/refs/explorer.zip')
 files=[]
 for n in z.namelist():
  if 'data/v1/folio/' not in n:continue
  p=Path(n).stem;f=json.loads(z.read(n))
  if not any(t[3]=='T1' for t in f['glyphs']):continue
  loc=P.parent/'stage38/cache'/(p+'.jpg')
  dest=P/'scans'/(p+'.jpg')
  if not loc.exists():
   options=[P.parent/d/(p+'.jpg') for d in ['stage34/hand/cache','stage35/trace/scans','stage32/radial']]+[dest.parent/(f['service'].split('/')[-1]+'.jpg')]
   src=next((x for x in options if x.exists()),None)
   if not src:print('Missing',p);continue
   if not dest.exists():dest.symlink_to(src)
   loc=dest
  if not __import__('os').getenv('REBUILD_WIDE') or f['width']>3400 and loc.parent.name=='cache':files.append(loc)
 with Pool(4) as pool:list(pool.imap_unordered(process,files))
