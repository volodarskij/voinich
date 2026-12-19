from iv import *
import zipfile,json,csv,subprocess,concurrent.futures
z=zipfile.ZipFile(B/'refs/explorer.zip')
def data(p):return json.loads(z.read(f'data/v1/folio/{p}.json'))
pages=list(dict.fromkeys(r.p for r in read() if r.kind=='Lf'))
def photo(u):
 f=B/'photos'/(u.split('/')[-1]+'.jpg')
 if not f.exists():subprocess.run(['curl','--retry','3','--max-time','90','-fsSL',u+'/full/!2300,1800/0/default.jpg','-o',str(f)],check=True)
 print(f.name,f.stat().st_size,flush=True)
if __name__=='__main__':
 with (B/'geometry.tsv').open('w') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n')
  w.writerow(['locus','scan','width','height','x0','y0','x1','y1'])
  for p in pages:
   d=data(p)
   for l,k,_,box,_ in d['lines']:
    if k=='L':w.writerow([l,d['service'].split('/')[-1],d['width'],d['height'],*(box or ['']*4)])
 with concurrent.futures.ThreadPoolExecutor(5) as pool:
  list(pool.map(photo,dict.fromkeys(data(p)['service'] for p in pages)))
