from pathlib import Path
import hashlib,os
D=Path(__file__).resolve().parent
PROJECT=D.parents[1]
def dependencies():
    base=D.parent
    files=set()
    files.update((base/'stage61/sources').glob('*.html'))
    files.update(base/'stage61'/p for p in ['corpus61.py','fetch.py','stream.py','wikilatin.py','out/sources.tsv'])
    files.update(base/p for p in ['stage30/refs/NOTICE.md','stage30/refs/explorer.zip','stage33/groups/labels.tsv','stage33/groups/davis.png','stage38/cache/f111r.jpg','stage38/cache/f114v.jpg','stage31/historical/articles.json','stage30/iv.py','stage38/iv.py','stage27/IT2a-n.txt'])
    files.update(PROJECT/p for p in ['data/ref/italian.txt','data/ZL3b-n.txt'])
    return sorted(files)
def digest(files,filename):
    (D/filename).write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+os.path.relpath(p,D)+'\n' for p in sorted(files)))
if __name__=='__main__':digest(dependencies(),'inputs.sha256')
