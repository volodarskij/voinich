"""Portable offline explorer. A compact integer lexicon keeps duplicate strings out of the HTML."""
import gzip,base64,json
from report import *
from pathlib import Path
def data(ed):
    ps=pages(ed)
    exp={m:[] for m in ['real',*GEN]}
    info={p['id']:[p['q'],p['lang'],[r['id'].split('.')[1] for r in p['lines']],
                        [j for j,r in enumerate(p['lines']) if r['head']]] for p in ps}
    words={'':0}
    for model in exp:
        for i in range(1 if model=='real' else 6):
            book=actual(ps) if model=='real' else read_book(ed,model,i)
            exp[model].append({k:[[words.setdefault(w,len(words)) for w in row] for row in grid] for k,grid in book.items()})
    scores={r['model']:[round(100*float(r['accuracy']),2)] for r in rows('detect/summary.tsv') if r['edition']==ed and r['method']=='all'}
    for r in rows('loss.tsv'):
        if r['ed']==ed:scores[r['model']].append(round(float(r['bperword']),4))
    trace=defaultdict(list)
    for r in rows('feedback/'+ed+'_f1r.tsv'):
        trace[r['id']].append([r[key] for key in ['draw','last','count','expected','before','after']])
    anomaly={p['id']:[0]*7 for p in ps}
    for r in rows('surprise/pages.tsv'):
        if r['ed']==ed:anomaly[r['page']][int(r['seed'])+1]=float(r['sum_sq'])
    groups=next(float(r['original']) for r in rows('surprise/summary.tsv') if r['ed']==ed and r['rule']=='sum_sq')
    return dict(exp=exp,words=list(words),info=info,trace=trace,scores=scores,anomaly=anomaly,group_rate=groups)
def main():
    obj={ed:data(ed) for ed in ['ZL','IT']}
    obj['free']=json.loads((ROOT/'free/book.json').read_text())
    obj['heads']=defaultdict(list)
    for r in rows('free/layout.tsv'):
        if r['head']=='1':obj['heads'][r['page']].append(int(r['line'])-1)
    raw=json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()
    payload=base64.b64encode(gzip.compress(raw,compresslevel=5,mtime=0)).decode()
    dst=ROOT.parents[1]/'Войнич_генератор.html'
    dst.write_text((ROOT/'viewer.template').read_text().replace('GZIP_DATA',payload))
    print(dst,dst.stat().st_size)
if __name__=='__main__':main()
