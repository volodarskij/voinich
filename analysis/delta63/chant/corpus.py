"""CC BY-NC-SA 4.0, CantusCorpus 1.0, see NOTICE.md."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import *
B=Path(__file__).resolve().parent
def latin(s):return simple(s).replace('v','u').replace('j','i')
def load_bank():
    d={}
    with gzip.open(B/'data/extract.tsv.gz','rt') as f:
        for i,row in enumerate(csv.reader(f,delimiter='\t')):
            if i:d['chant.'+row[0]]=row[4]
    return d
def make_chants():
    inp=B/'data/chants.csv'
    target=json.loads((B/'data/latest.json').read_text())
    assert 'sha256:'+sha(inp)==next(x['digest'] for x in target['assets'] if x['name']==inp.name)
    seen=set();rows=0;coverage=Counter()
    csv.field_size_limit(1<<24)
    with inp.open(encoding='utf-8-sig',newline='') as f,gzip.GzipFile(filename=str(B/'data/extract.tsv.gz'),mode='wb',mtime=0) as output:
        import io
        with io.TextIOWrapper(output,encoding='utf-8',newline='') as stream:
            tab=csv.writer(stream,delimiter='\t',lineterminator='\n')
            tab.writerow(['row','id','link','field','sequence'])
            for i,r in enumerate(csv.DictReader(f),1):
                rows+=1
                for field in ('full_text','incipit'):
                    w=r[field]
                    if not w:continue
                    s=latin(w)
                    if len(s)<12:continue
                    if s in seen:continue
                    tag=str(i)+('a' if field=='full_text' else 'b')
                    seen.add(s)
                    coverage[field]+=1;coverage[field+'_n']+=len(s)
                    tab.writerow([tag,r['cantus_id'],r['chantlink'],field,s])
    tsv(B/'counts.tsv','rows sequences letters full_count full_letters incipit_count incipit_letters',[(rows,len(seen),sum(map(len,seen)),coverage['full_text'],coverage['full_text_n'],coverage['incipit'],coverage['incipit_n'])])
    print(rows,len(seen),coverage)
if __name__=='__main__':make_chants()
