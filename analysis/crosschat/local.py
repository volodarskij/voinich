"""Exploratory follow-up. Does a paired leaf help beyond completed lines?"""
from bifolio import stroke_data, groups, np
from pathlib import Path
import csv

def compare(ed,out):
    y,p,positions,data = stroke_data(ed)
    from transfer import adjust
    labels = np.eye(4)[y]
    names = ['line','partner','pool','partner_without_d_qok']
    raw = np.repeat(p[:,None,:],len(names),axis=1)
    use = np.zeros(len(y),bool)
    stems = np.array([a.stem for a in data])
    pages = np.array([a.side for a in data])
    for (q,h,language),partners in groups.items():
        ill = {'T':'S','M':'B'}.get(q,'H')
        members = {a:positions[q,h,language,ill,a] for a in partners}
        n = min([32]+[len(v) for v in members.values()])
        for a,ix in members.items():
            use[ix] = True
            donor = members[partners[a]]
            assert not set(ix).intersection(donor)
            others = [jx for b,jx in members.items() if b not in (a,partners[a])]
            subset = [k for k in donor if stems[k] not in ('d','qok')]
            for j,donors in enumerate(([donor],others,[subset]),1):
                if not donors[0]:
                    continue
                count = min([n]+[len(v) for v in donors])
                obs = np.mean([labels[v].mean(0) for v in donors],axis=0)
                exp = np.mean([p[v].mean(0) for v in donors],axis=0)
                raw[ix,j] *= (4+count*obs)/(4+count*exp)
    raw /= raw.sum(2, keepdims=True)
    # Use the same page adjustment as in stage 39. In each column it sees
    # only the residuals left after that column's own donor correction.
    adaptive,hist = adjust(raw,y,data,.65,False)
    mt = np.array([a.q in ('M','T') for a in data])
    shared = set(pages[use & mt & (stems=='d')]) & set(pages[use & mt & (stems=='qok')])
    mask = use & mt & np.isin(pages,list(shared))
    for title,sel in [('all',use),('M+T',use & mt),('other',use & ~mt),
                      ('d',use & (stems=='d')),('qok',use & (stems=='qok')),
                      ('matched_d',mask & (stems=='d')),('matched_qok',mask & (stems=='qok')),
                      ('first_line',use & (hist==0)),('later',use & (hist>0))]:
        for tag,array in [('plain',raw),('page',adaptive)]:
            v = array[sel]
            hits = v.argmax(2)==y[sel,None]
            loss = -np.log2(v[np.arange(len(v)),:,y[sel]])
            for j,name in enumerate(names):
                out.writerow([ed,title,len(set(pages[sel])),tag,name,len(v),
                     hits[:,j].sum(),round(hits[:,j].mean()*100,3),round(loss[:,j].mean(),6),
                     round((loss[:,0]-loss[:,j]).mean(),6)])

if __name__ == '__main__':
    with Path(__file__).with_name('local.tsv').open('w', encoding='utf8',newline='') as stream:
        out = csv.writer(stream,delimiter='\t',lineterminator='\n')
        out.writerow('reading sample pages history donor n correct pct bits gain_vs_line_same_history'.split())
        for ed in ('ZL','IT'):
            compare(ed,out)
