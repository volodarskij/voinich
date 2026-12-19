from pathlib import Path
import gzip,hashlib,subprocess,csv,concurrent.futures as cf,re
D=Path(__file__).resolve().parent
def get(r):
 name=r['id'];p=D/'raw'/(name+'.xml.gz')
 if p.exists():b=gzip.decompress(p.read_bytes())
 else:
  b=subprocess.check_output(['curl','-fsSL','--max-time','35','--retry','2',r['url']])
 assert hashlib.sha256(b).hexdigest()==r['sha256'],name
 text=b.decode('utf-8')
 lic=re.findall('<licence [^>]*target="([^"]+)',text)
 if not p.exists():p.write_bytes(gzip.compress(b,mtime=0))
 title=' '.join(re.sub('<[^>]+>','',re.search('<title[^>]*>(.*?)</title>',text,re.S).group(1)).split())
 return [name,r['url'],r['sha256'],len(b),text.count('<ex>'),text.count('<lb '),';'.join(lic),title]
if __name__=='__main__':
 (D/'raw').mkdir(exist_ok=True)
 with cf.ThreadPoolExecutor(4) as pool:
    rec=list(pool.map(get,csv.DictReader(open(D/'old.tsv'),delimiter='\t')))
 with open(D/'sources.tsv','w') as f:
    w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow('id url sha256 size ex lb licence title'.split());w.writerows(rec)

