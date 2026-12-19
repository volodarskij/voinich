"""Ablate physical information in a fixed group of 428 puzzles."""
from templates import *
def from_table():
    out={}
    for r in read(B/'medians.tsv'):
        stats,gaps=out.setdefault(r['excluded'],({},(float(r['inner']),float(r['outer']))))
        stats[r['glyph']]=np.array([float(r[k]) for k in ('w','down','up')])
    return out

def approx(d,inds,gs,table,h,mode):
    # Same sequence of sign names, with progressively different x coordinates.
    stats,gaps=table;W=d['words']
    lo=np.zeros((d['width']+4)//5);hi=lo.copy()
    for u in inds:
        if not W[u][8]:continue
        start=W[u][8][0];end=W[u][8][2]
        seq=[t[1] for t in gs[u]]
        if not seq:continue
        sig=[stats.get(t,stats['*']) for t in seq]
        length=sum(z[0]for z in sig)+gaps[0]*(len(sig)-1)
        if length<=0:continue
        scale=(end-start)/length if mode=='word' else h
        x=start
        for t,(w,a,b) in zip(gs[u],sig):
            if t[3]=='T1' and t[2]:
                sl=slice(max(0,ceil(x/5)),ceil((x+scale*w)/5))
                lo[sl]=np.maximum(lo[sl],a)
                hi[sl]=np.maximum(hi[sl],b)
            x+=scale*(w+gaps[0])
    return lo,hi

def compare_mask(z,mask):
    if mask.sum()<60:return
    a,b,c,d=z
    bot=(a[0]-c[0])[mask];top=(d[1]-b[1])[mask]
    return np.mean((bot-bot.mean())*(top-top.mean()))

def score_page(d,tables):
    P=lineprofiles(d)
    if not P:return
    lines,gs=index(d)
    q=d['quire'];table=tables[q]
    T=typeprofiles(d,P,table[0])
    for ix in chunks(d):
        if not all(j in P for j in ix):continue
        mask=np.logical_and.reduce([P[j][0]for j in ix])
        if mask.sum()<60:continue
        def seq(j):
            return [''.join(t[1] for t in gs[u]) or '?' for u in lines[j]]
        marks=[seq(j) for j in ix]
        r=dict(p=d['folio'],q=q,sheet=d['bifolio'],start=d['lines'][ix[0]][0])
        keep=mask.copy();keep2=mask.copy()
        for j in ix:
            loc=[d['words'][u][8] for u in lines[j] if d['words'][u][8]]
            keep[:ceil(loc[0][2]/5)]=False;keep[ceil(loc[-1][0]/5):]=False
            keep2[:ceil(loc[0][0]/5)+50]=False;keep2[ceil(loc[-1][2]/5)-50:]=False
        for name,method in [('R1',P),('R4',T)]:
            z=[method[j][1:3] for j in ix]
            r[name]=compare_mask(z,mask)
            r[name+'_noedge']=compare_mask(z,keep)
            r[name+'_center']=compare_mask(z,keep2)
        for mode in ['word','origin']:
            z=[approx(d,lines[j],gs,table,P[j][5],mode)for j in ix]
            r[mode]=compare_mask(z,mask)
        # Rebuild strings based on the T1 glyph inventory, without any real
        # locations in the test. The cut into quartets is held fixed.
        for omit in [0,1]:
            z=[simulate(w[omit:],table)for w in marks]
            r['no_x'+str(omit)]=compare_four(z) if min(len(u[0]) for u in z)>0 else None
        yield r

def main():
    t=from_table()
    rows=[row for d in pages()for row in score_page(d,t)]
    pri={r['start']:r for r in read(B/'puzzle_rows.tsv')}
    typ={r['start']:r for r in read(B/'type_rows.tsv')}
    assert len(rows)==len(pri)
    for r in rows:
        assert abs(r['R1']-float(pri[r['start']]['C']))<1e-10
        assert abs(r['R4']-float(typ[r['start']]['R4']))<1e-10
    save(B/'matched_rows.tsv',rows)
    tests=list(rows[0])[4:]
    res=[assess_sign(rows,col) for col in tests]
    for book in ['ZL','IT']:
        txt={r['start']:r for r in read(B/'text_rows.tsv')if r['version']==book}
        cross=[dict(r,R5=txt[r['start']]['R5'])for r in rows if r['start'] in txt]
        for c in ['R1','R4','word','no_x0','R5']:
            s=assess_sign(cross,c);s['which']='also_'+book;res.append(s)
    save(B/'matched.tsv',res)
    print([(a['test'],a['which'],a['wins'],a['n']) for a in res])
if __name__=='__main__':main()
