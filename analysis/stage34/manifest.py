from source import *
from hashlib import sha256
def out():
 z=[]
 for f in sorted(B.rglob('*.tsv')):
    if not any(a in f.parts for a in ('raw','cache','retracted')):
      z.append(sha256(f.read_bytes()).hexdigest()+'  '+str(f.relative_to(B)))
 (B/'results.sha256').write_text('\n'.join(z)+'\n')
if __name__=='__main__':out()
