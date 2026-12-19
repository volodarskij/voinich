"""Follow-up spatial sensitivity analysis. Run with python3 -B boxes.py.
Coordinate data from Simone Systems Research, Voynich Explorer 1.3.1,
CC BY 4.0, including Ryan Allen, Voynich glyph map, ryanallen.com/voynich.
See ../refs/NOTICE.md for all credits, sources, licences and caveats.
"""
from rings import DIR, Z, I, TRAIN, TEST, load, clean, eligible, lev, stats
import collections, csv, hashlib, json, math, re, zipfile
import numpy as np

ARCH = DIR.parent / 'refs' / 'explorer.zip'
ZL, IT = load(Z),load(I)
TARGET = list(csv.DictReader((DIR/'targets.tsv').read_text().splitlines(),delimiter='\t'))
def center(box):
    return np.array([(box[0]+box[2])/2,(box[1]+box[3])/2])
def union(boxes):
    if not boxes or any(b is None for b in boxes): return None
    return [min(b[0] for b in boxes),min(b[1] for b in boxes),
            max(b[2] for b in boxes),max(b[3] for b in boxes)]
def polar(origin,box):
    if box is None: return np.nan, np.nan
    x,y = center(box)-origin
    return np.degrees(np.arctan2(x,-y))%360, np.hypot(x,y)
def diff(a,b):
    return (a-b+180)%360-180
def good(ws):
    return all(w[2] and set(w[7]) <= {'T1','TA','T1U','T2','T3'} for w in ws)
def q(v):
    return np.round(np.nanpercentile(v,[50,90]),2).tolist()
def build(pages, z, quality):
    result=[]
    count=collections.Counter()
    word_err=[]; label_err=[]; radial=[]
    for page in pages:
        data=json.loads(z.read(f'data/v1/folio/{page}.json'))
        assert data['release']=='1.3.1'
        lines={l[0]:l for l in data['lines']}
        ccs=[l[0] for l in data['lines'] if l[1]=='C']
        origin=np.median([center(lines[c][3]) for c in ccs],axis=0)
        words=collections.defaultdict(list)
        for w in data['words']:
            words[data['lines'][w[1]][0]].append(w)
        for k in lines:
            ts=clean(ZL[k]).split('.')
            assert len(ts)==len(words[k])
            assert all(not eligible(a) or a==b[3] for a,b in zip(ts,words[k]))
        angle={};radius={}; median={};starts={}
        for c in ccs:
            angle[c],radius[c]=map(np.array,zip(*(polar(origin,w[2]) for w in words[c])))
            median[c]=np.nanmedian(radius[c])
            starts[c]=next(int(r['start_min'])/2 for r in TARGET if r['cc']==c) if any(r['cc']==c for r in TARGET) else np.nan
        for i,c in enumerate(ccs[:-1]):
            rows=[r for r in TARGET if r['cc']==c]
            if not rows: continue
            inner=ccs[i+1]
            labs=[r['label'] for r in rows]
            la,lr=map(np.array,zip(*(polar(origin,lines[l][3]) for l in labs)))
            figure=np.array([float(r['figure_min'])/2 for r in rows])
            lq=np.array([good(words[l]) for l in labs])&(lr>=median[inner])&(lr<=median[c])
            cq=np.array([good([w]) for w in words[c]])&(abs(radius[c]/median[c]-1)<=.15)
            dl=abs(diff(la,figure))
            da=diff(np.roll(angle[c],-1),angle[c])
            count.update(labels=len(labs), boxed_labels=int(np.isfinite(la).sum()),
                good_labels=int(lq.sum()),safe_labels=sum(all(w[8] for w in words[l]) for l in labs),
                words=len(words[c]), boxed_words=int(np.isfinite(angle[c]).sum()),
                good_words=int(cq.sum()),safe_words=sum(bool(w[8]) for w in words[c]),
                backward=int((da<0).sum()),edges=int(np.isfinite(da).sum()),
                large_label=int((dl>30).sum()))
            label_err.extend(dl)
            radial.extend(abs(radius[c]/median[c]-1)*100)
            s=clean(ZL[c])
            predicted=np.array([starts[c]+180*(m.start()+m.end())/len(s) for m in re.finditer('[^.]+',s)])
            dw=abs(diff(angle[c],predicted))
            word_err.extend(dw)
            count.update(large_word=int((dw>30).sum()))
            quality.writerow([page,c,inner,*np.round(origin,1),len(labs),np.isfinite(la).sum(),lq.sum(),*q(dl),
                len(words[c]),np.isfinite(angle[c]).sum(),cq.sum(),*q(dw),sum(da<0),sum(np.isfinite(da))])
            for boundary,k in [('outer',c),('inner',inner)]:
                s=clean(ZL[k]); tokens=list(re.finditer('[^.]+',s)); ws=words[k]
                options=[]
                for j,w in enumerate(ws):
                    for end in range(j,min(j+2,len(ws))):
                        block=ws[j:end+1]
                        phi,r=polar(origin,union([v[2] for v in block]))
                        if not np.isfinite(phi): continue
                        limited=bool(good(block) and all(abs(radius[k][j:end+1]/median[k]-1)<=.15))
                        baseline=(starts[k]+180*(tokens[j].start()+tokens[end].end())/len(s))%360
                        text='.'.join(t.group() for t in tokens[j:end+1])
                        alt='.'.join(v[4] or '?' for v in block)
                        options.append((text,alt,phi,baseline,limited,'+'.join(v[0] for v in block)))
                result.append((boundary,k,labs,la,lq,figure,options))
    print('Geometry',dict(count),'absolute deviations p50 / p90: angle(word vs proxy)',q(word_err),
          'angle(label vs figure)',q(label_err),'word radius %',q(radial))
    return result
def test(data,detail,source='ZL',mode='boxes',strict=False,boundary='outer'):
    matrices=[]; n=0; hits=[]; closest=[]
    for b,k,labs,la,lq,figure,options in data:
        if b!=boundary: continue
        keep=np.isfinite(la)&(lq if strict else True)
        rows=np.where(keep)[0]
        if len(rows)<2: continue
        L=la[rows] if mode=='boxes' else figure[rows]
        opts=[o for o in options if (o[4] or not strict) and eligible(o[int(source=='IT')].replace('.',''))]
        W=np.array([o[3] if mode=='proxy' else o[2] for o in opts])
        gap=abs(diff(L[:,None],W[None,:]))
        M=np.zeros((len(rows),len(rows)),int)
        for j,i in enumerate(rows):
            label=labs[i]
            x=clean((ZL if source=='ZL' else IT)[label]).replace('.','')
            if not eligible(x): continue
            n+=1
            S=np.array([[16,4,1,0][lev(x,o[int(source=='IT')].replace('.',''))] for o in opts])
            M[j]=((gap<=30)*S).max(axis=1,initial=0)
            for a in np.flatnonzero(S==16):
                nearest=rows[np.argmin(gap[:,a])]
                d=float(gap[j,a]); item=(label,x,k,round(d,1),labs[nearest])
                hits.append(item)
                if i==nearest: closest.append(item)
                if mode=='boxes' and not strict:
                    detail.writerow([source,b,label,x,round(figure[i],2),round(la[i],2),opts[a][5],
                        round(W[a],2),round(d,2),labs[nearest],round(gap[:,a].min(),2),int(lq[i] and opts[a][4])])
        matrices.append(M)
    print(source,boundary,mode,'filtered' if strict else 'available',n,stats(matrices),stats(matrices,True),
          'exact ±30°, nearest, total',sum(h[3]<=30 for h in hits),len(closest),len(hits))
    if mode=='boxes' and not strict: print(' exact:',hits)
def nearest_check(data):
    """Distribution for the number of exact pairs landing on the nearest label,
    rotating each row once and using the same shift for its two boundaries."""
    groups=collections.defaultdict(list)
    for b,k,labs,la,lq,figure,options in data:
        rows=np.where(np.isfinite(la))[0]
        if not len(rows): continue
        for o in options:
            x=o[0].replace('.','')
            if not eligible(x): continue
            for j,i in enumerate(rows):
                if clean(ZL[labs[i]]).replace('.','')!=x: continue
                a=int(np.argmin(abs(diff(la[rows],o[2]))))
                groups[tuple(labs[r] for r in rows)].append((a-j)%len(rows))
    pmf=np.array([1.])
    for labs,hits in groups.items():
        n=len(labs)
        pmf=np.convolve(pmf,np.bincount(np.bincount(hits,minlength=n))/n)
    print('Nearest ZL: exact pairs, observed nearest, expected nearest, P(0)',
        sum(map(len,groups.values())),sum(h.count(0) for h in groups.values()),
        round(float(pmf @ np.arange(len(pmf))),3),round(float(pmf[0]),4))

if __name__=='__main__':
    for line in (DIR/'boxes.sha256').read_text().splitlines():
        digest,path=line.split()
        assert hashlib.sha256((DIR/path).read_bytes()).hexdigest()==digest
    with zipfile.ZipFile(ARCH) as z, (DIR/'boxes_quality.tsv').open('w') as qf, (DIR/'boxes_exact.tsv').open('w') as ef:
        Q=csv.writer(qf,delimiter='\t',lineterminator='\n')
        E=csv.writer(ef,delimiter='\t',lineterminator='\n')
        Q.writerow('page outer inner cx cy labels boxed_l filtered_l diff_l50 diff_l90 words boxed_w filtered_w diff_w50 diff_w90 backward edges'.split())
        E.writerow('source boundary label text figure_deg label_deg words word_deg gap_deg nearest nearest_gap_deg passes_filter'.split())
        for pages in [TRAIN,TEST]:
            print('Pages',pages)
            data=build(pages,z,Q)
            nearest_check(data)
            for src in ['ZL','IT']:
                for strict in [False,True]:
                    for mode in ['boxes','figure','proxy']:
                        test(data,E,src,mode,strict)
                    test(data,E,src,'boxes',strict,'inner')
