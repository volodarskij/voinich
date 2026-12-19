"""Build the letter-normalized, word-separated bank from locally archived sources."""
from core import *
import json,sys,hashlib,gzip,unicodedata
alphabet='abcdefghiklmnopqrstuxyz'
hold={'macer','pliny_XXV','celsus_VIII','isidore_III'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(w):
    w=unicodedata.normalize('NFD',w.lower().replace('æ','ae').replace('œ','oe').replace('ß','ss'))
    w=''.join(c for c in w if not unicodedata.combining(c))
    return w.translate(str.maketrans('jvw','iuu'))
def documents():
    path=B.parent/'stage61'
    sys.path.insert(0,str(path))
    from wikilatin import extract
    for r in read(path/'out/sources.tsv'):
        f=ROOT/r['file']
        assert sha(f)==r['sha256']
        if r['id']=='macer':
            a=[w for t in json.loads(f.read_text()) for w in re.findall(r'[^\W\d_]+',t['text'].lower())]
        else:a=extract(f.read_text())
        assert len(a)==int(r['words'])
        yield r['id'],[s for w in a if (s:=norm(w)) and set(s)<=set(alphabet)]
def save():
    content=''.join(doc+'\t'+' '.join(words)+'\n' for doc,words in documents())
    (B/'inputs/alphabet_lexicon.tsv.gz').write_bytes(gzip.compress(content.encode('utf-8'),compresslevel=9,mtime=0))
def load():
    with gzip.open(B/'inputs/alphabet_lexicon.tsv.gz','rt') as f:
        return {s.split('\t')[0]:s.split('\t')[1].strip().split() for s in f}
if __name__=='__main__':
    if '--extract' in sys.argv:save()
    lib=load()
    assert len(lib)==36 and hold<=set(lib)
    write('alphabet_bank.tsv','id split words unique',[(k,'held' if k in hold else 'bank',len(a),len(set(a))) for k,a in lib.items()])
    print(len(lib),sum(map(len,lib.values())),len(set().union(*lib.values())))
