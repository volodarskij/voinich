"""Offline inspection of decoded candidate packets, calculated once by the inference scripts."""
from grade import ROOT,read,ids,MODES
import json
from pathlib import Path
TITLE='Войнич_восстановление'
def main():
    expected=ids(read('private/truth.tsv'))
    order=[k for k,r in expected.items() if r['method']=='interval']
    words={r['id']:sum(r['lines'],[])[:24] for r in map(json.loads,(ROOT/'public/test.jsonl').read_text().splitlines())}
    blind=ids(read('out/blind.tsv'))
    ps=[dict(id=k,lang=expected[k]['lang'],words=words[k],score=float(blind[k]['score'])) for k in order]
    data={}
    def add(name,rows):
        index=ids(rows)
        data[name]=[index[k]['stream'] for k in order]
    for m in MODES:add(m,[r for r in read('out/forecasts.tsv') if r['model']==m])
    for n in range(8,25,2):add('r'+str(n),[r for r in read('out/rounded.tsv') if int(r['digits'])==n])
    for n in read('out/strength_check.tsv'):add('b'+n['b'],[r for r in read('out/grid.tsv') if r['b']==n['b']])
    assert data['author']==data['b4'] and data['raw']==data['boff']
    assert all(v==expected[k]['packet'] for k,v in zip(order,data['author']))
    obj=dict(pages=ps,streams=data,metrics=read('out/metrics.tsv'),strength=read('out/strength_check.tsv'))
    body=(ROOT/'viewer.template').read_text().replace('INSERT_DATA',json.dumps(obj,separators=(',',':')))
    (ROOT.parents[1]/(TITLE+'.html')).write_text(body)
if __name__=='__main__':main()
