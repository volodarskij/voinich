import os,csv,time,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
def one(r):
    job,cat,n=r
    start=time.monotonic()
    with open(f'tmp/{job}.in','rb') as src, open(f'tmp/{job}.out','wb') as out:
        subprocess.run(['tmp/screen',f'tmp/letter.{cat}.bin'],stdin=src,stdout=out,check=True)
    print(job,n,round(time.monotonic()-start,2),flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(one,list(csv.reader(open('jobs.tsv'),delimiter='\t'))[1:]))
