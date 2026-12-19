"""Interactive local graph report, using only the exported rows."""
from archive_graph import *
import json
def main():
    def table(file):return read(D/file)
    meta={k:table('out/'+k+'.tsv') for k in ('nodes','similar','evidence','frames')}
    meta['adj']=table('adj/edges.tsv')
    meta['texts']={ed:{r['id']:[r['words'],r['cuts']] for r in read(EX/f'data/{ed}_test_gold.tsv')} for ed in EDS}
    raw=json.dumps(meta,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    t=(D/'template.html').read_text()
    assert '</' not in raw and t.count('@DATA@')==1
    dest=BASE/(TITLE+'.html')
    dest.write_text(t.replace('@DATA@',raw))
    print(dest.name,dest.stat().st_size)
if __name__=='__main__':main()
