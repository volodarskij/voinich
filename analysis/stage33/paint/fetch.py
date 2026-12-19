"""Вернуть отсутствующие исходные ответы Йеля по манифесту. Существующие только проверить."""
from pathlib import Path
import csv, subprocess, concurrent.futures
from hashlib import sha256
P=Path(__file__).resolve().parent
def fetch(r):
 f=P/r['file']
 if not f.exists():
  data=subprocess.check_output(['curl','--retry','2','--max-time','40','-fsSL',r['url']])
  if sha256(data).hexdigest()!=r['sha256']:raise ValueError('Ответ изменился: '+r['url'])
  f.write_bytes(data)
 if sha256(f.read_bytes()).hexdigest()!=r['sha256']:raise ValueError(f)
if __name__=='__main__':
 with (P/'tiles.tsv').open() as h, concurrent.futures.ThreadPoolExecutor(4) as pool:
  print('Файлов проверено:',len(list(pool.map(fetch,csv.DictReader(h,delimiter='\t')))))
