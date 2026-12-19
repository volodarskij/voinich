"""При необходимости дозагрузить отсутствующие оригинальные JPEG из IIIF Йеля."""
from pathlib import Path
import csv
import subprocess
from concurrent.futures import ThreadPoolExecutor

B=Path(__file__).resolve().parent

def get(row):
    filename,url=row
    path=B/filename
    if path.exists():
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    data=subprocess.check_output(['curl','-fsSL','--max-time','45','--retry','3',url])
    if not data.startswith(b'\xff\xd8'):
        raise ValueError(url)
    path.write_bytes(data)

if __name__=='__main__':
    with (B/'urls.tsv').open() as f:
        rows=list(csv.reader(f,delimiter='\t'))[1:]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(get,rows))
