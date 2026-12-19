"""Независимые контрасты страниц одной и той же четвёрки."""
from collections import defaultdict, Counter
from itertools import product, combinations
from pathlib import Path
from zipfile import ZipFile
import re, json, csv
import numpy as np

D = Path(__file__).resolve().parent
S = D.parent
I = S/'ink'
ABC = ('o', 'a', 'd', 'y', 'ch')
HERB = 'ABCDEFG'
SEED = 38416
REPS = 199


def read(path):
    with open(path) as f:
        return list(csv.DictReader(f, delimiter='\t'))


def write(path, rows):
    with open(D/path,'w') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def distinct_pages(records, x, extra):
    shots = defaultdict(set)
    participants = defaultdict(set)
    dim = {}
    seen = set()
    pages = defaultdict(list)
    for i, t in enumerate(records):
        p = t['p']
        pages[p].append((i,t))
    with ZipFile(S.parent/'stage30/refs/explorer.zip') as archive:
        for p, rows in pages.items():
            raw = json.loads(archive.read('data/v1/folio/'+p+'.json'))
            side = re.match(r'f\d+[rv]', p)[0]
            sh = raw['bifolio']
            shots[side].add(raw['service'].split('/')[-1])
            participants[sh].add(side)
            dim[p] = [raw['width'], raw['height']]
            assert raw['folio'] == p
            glyphs = raw['glyphs']
            for i, t in rows:
                assert t['q'] == raw['quire'] and t['sheet'] == sh
                n = int(t['ix'])
                assert (p,n) not in seen
                seen.add((p,n))
                k,g,box,tier,conf,_ = glyphs[n]
                word = raw['words'][k]
                line = raw['lines'][word[1]]
                assert t['word'] == word[0] and t['line'] == line[0] and line[1] == 'P'
                assert tier == t['tier'] == 'T1' and t['g'] == g
                for d, key in [(-1, 'pre'), (+1, 'post')]:
                    near = glyphs[n+d] if 0 <= n+d < len(glyphs) else None
                    assert t[key] == (near[1] if near and near[0] == k else '#')
                a, b, c, e = box
                assert [a,b,c-a,e-b] == [int(t[h]) for h in ('x','y','w','h')]
                assert (e-b,c-a) == tuple(x[i,127:129])
    out = []
    groups = {}
    spans = dict(zip('ABCDEFGMT', [(k,k+7) for k in range(1,57,8)]+[(75,84),(103,116)]))
    for sh, vs in sorted(participants.items()):
        ps = sorted(vs, key=lambda p:(int(p[1:-1]),p[-1]))
        overlap = [a+'+'+b for a,b in combinations(ps,2) if shots[a] & shots[b]]
        out.append(dict(sheet=sh, pages=','.join(ps),
                        cameras=' '.join(','.join(sorted(shots[p])) for p in ps),
                        shared=','.join(overlap), complete=int(len(vs)==4)))
        if len(vs)!=4:
            continue
        a, b, c, d = ps
        assert b == a[:-1]+'v' and d == c[:-1]+'v' and a.endswith('r') and c.endswith('r')
        if not extra:
            lo,hi = spans[sh[0]]
            assert (int(a[1:-1]), int(c[1:-1])) == (lo+int(sh[1:])-1,hi-int(sh[1:])+1)
            assert not overlap
        groups[sh] = ps
    if not extra:
        assert len(set.union(*shots.values())) == len(shots)
    return groups, out, dim


def slopes(records, dim):
    xs = np.asarray([[int(t['x'])+int(t['w'])/2, int(t['y'])+int(t['h'])/2] for t in records])
    gg = np.asarray([t['g'] for t in records])
    level = {g: np.median([int(t['h']) for t in records if t['g']==g])/2 for g in ABC}
    yy = xs[:,1]+np.asarray([level[g] if g!='y' else level['o'] for g in gg])
    lines = defaultdict(list)
    per = defaultdict(list)
    for i,t in enumerate(records):
        lines[t['p'], t['line']].append(i)
    slopes = {}
    modes = Counter()
    for (p,l), ix in lines.items():
        a,b = np.triu_indices(len(ix),1)
        u,v = np.array(ix)[a], np.array(ix)[b]
        apart = abs(xs[u,0]-xs[v,0]) >= 150
        same = apart & (gg[u] == gg[v])
        if same.sum() >= 3:
            keep = same
            modes['same'] += 1
        elif apart.sum() >= 3:
            keep = apart
            modes['mixed'] += 1
        else:
            modes['page'] += 1
            continue
        u,v = u[keep],v[keep]
        value = np.median((yy[u]-yy[v])/(xs[u,0]-xs[v,0]))
        slopes[l] = value
        per[p].append(value)
    page = {p:np.median(per[p]) if per[p] else 0. for p in dim}
    angle = np.array([slopes.get(t['line'], page[t['p']]) for t in records])
    page_angle = np.array([page[t['p']] for t in records])
    print('Оценки наклонов', modes)
    return angle, page_angle, xs/np.asarray([dim[t['p']] for t in records])


def predict(features, target, qq, gg):
    res = np.empty_like(target)
    for g in ABC:
        for q in set(qq):
            tr = (gg==g) & (qq!=q)
            te = (gg==g) & (qq==q)
            center = features[tr].mean(axis=0)
            scale = features[tr].std(axis=0).clip(min=1e-8)
            def design(mask):
                x = np.clip((features[mask]-center)/scale, -4., 4.)
                return np.column_stack((x, x*x, np.ones(len(x))))
            a = design(tr)
            penalty = np.eye(a.shape[1]) * (.001*len(a))
            penalty[-1,-1] = 0.
            coeff = np.linalg.solve(a.T@a + penalty, a.T@target[tr])
            res[te] = design(te) @ coeff
    return res


def contrast(m):
    # Порядок ar av br bv. В каждой сумме все четыре страницы встречаются по разу.
    a,b,c,d = m
    return 2*np.stack([((a-c)*(d-b)).sum(-1), ((a-b)*(d-c)).sum(-1)], axis=-1)


def changes(features, gg, groups, records):
    ix = defaultdict(list)
    context = defaultdict(lambda:defaultdict(list))
    for i,t in enumerate(records):
        key = (re.match(r'f\d+[rv]',t['p'])[0],t['g'])
        ix[key].append(i)
        context[key][t['pre'],t['post']].append(i)
    z = defaultdict(dict)
    samples = []
    for sh,ps in groups.items():
        for name,f in features.items():
            if name in ('interior', 'same_samples'):
                mask = np.isfinite(features['interior'][:,0])
            by_type, by_ctx = [], []
            for g in ABC:
                keys = [(p,g) for p in ps]
                data = [ix[k] for k in keys]
                if name in ('interior','same_samples'):
                    data = [[j for j in gr if mask[j]] for gr in data]
                if not all(data):
                    continue
                by_type.append(contrast([f[sel].mean(axis=0) for sel in data]))
                if name not in ('raw','residual','corrected_soft','resid_soft'):
                    continue
                choices = sorted(set.intersection(*(set(context[k]) for k in keys)))
                if not choices:
                    continue
                selections = [[context[k][item] for k in keys] for item in choices]
                counts = np.asarray([[len(ids) for ids in cell] for cell in selections])
                weights = 4/(1/counts).sum(axis=1)
                vector = [contrast([f[sel].mean(axis=0) for sel in cell]) for cell in selections]
                by_ctx.append(np.average(vector, weights=weights, axis=0))
                if name=='raw':
                    samples.append(dict(sheet=sh,g=g,contexts=len(choices),
                                        n=int(counts.sum()),available=sum(map(len,data)),
                                        harmonic=weights.sum()))
            z[name][sh] = np.mean(by_type,axis=0)
            if by_ctx:
                z[name+'_ctx'][sh] = np.mean(by_ctx, axis=0)
    return z, samples, ix, context


def shuffle(f,groups,ix,context):
    rng = np.random.default_rng(SEED)
    values = {}
    for sh, ps in groups.items():
        glyphs = []
        for g in ABC:
            keys = [(p,g) for p in ps]
            choices = sorted(set.intersection(*(set(context[k]) for k in keys)))
            if not choices:
                continue
            sizes = np.asarray([[len(context[k][t]) for k in keys] for t in choices])
            w = 4 / (1/sizes).sum(axis=1)
            means = []
            for k, lengths in zip(keys, sizes.T):
                order = rng.permuted(np.broadcast_to(ix[k],(REPS,len(ix[k]))),axis=1)
                start = np.r_[0,np.cumsum(lengths)[:-1]]
                m = np.add.reduceat(f[order[:,:sum(lengths)]],start,axis=1)/lengths[None,:,None]
                means.append(m)
            glyphs.append(np.average(contrast(means),weights=w,axis=1))
        if glyphs:
            values[sh] = np.mean(glyphs,axis=0)
    return values


def stats(z):
    q = np.asarray([s[0] for s in z])
    v = np.stack(list(z.values()))
    yes = v>1.e-10
    no = v< -1.e-10
    counts = (yes.astype(int)-no.astype(int))
    sub = np.stack([counts[q==t].sum(axis=0) for t in sorted(set(q))])
    sign = np.asarray(list(product((-1,1), repeat=len(sub))))
    p = ((sign @ sub) >= sub.sum(axis=0)).mean(axis=0)
    return dict(n=len(z),face=int(yes.all(1).sum()),FB=int(yes[:,0].sum()),FL=int(yes[:,1].sum()),
                p_FB=p[0],p_FL=p[1],dFB=np.mean(v[:,0]),dFL=np.mean(v[:,1]))


def main():
    sheets = []
    for prefix in ('extra','all'):
        records = read(I/(prefix+'.tsv'))
        x = np.load(I/(prefix+'.npz'))['x'].astype(float)
        groups, checks, dim = distinct_pages(records,x,prefix=='extra')
        sheets.extend(checks)
        gg = np.asarray([r['g'] for r in records])
        qq = np.asarray([r['q'] for r in records])
        h = x[:,:78]
        base = changes({'raw':h},gg,groups,records)[0]['raw']
        ref = {r['sheet']:r for r in read(I/'face.tsv')
               if r['set']==prefix and r['method']=='hinge'}
        assert set(base)==set(ref)
        errors = [abs(base[s][i]-float(ref[s][key])) for s in base for i,key in enumerate(('dFB','dFL'))]
        print(prefix, len(records), 'максимальная погрешность разности', max(errors))
        assert max(errors)<1.e-10
        if prefix == 'extra':
            print('Без общего снимка',stats({t['sheet']:base[t['sheet']] for t in checks
                                           if t['complete'] and not t['shared']}))
    write('pages.tsv',sheets)
    angle, page, location = slopes(records,dim)
    refreshed = dict(np.load(D/'recomputed.npz'))
    local = refreshed.pop('local_slope')
    print('Пригодны вдали от границы', np.isfinite(refreshed['interior'][:,0]).sum(),
          'корреляция двух оценок наклона', np.corrcoef(angle,local)[0,1])
    lean = np.column_stack([angle, page, local])
    weight = x[:,125:127]
    all_hints = np.column_stack((lean, weight, x[:,114:117],x[:,122:125], x[:,127:130],
                                 location, [float(t['confidence']) for t in records]))
    pred = predict(all_hints, h, qq, gg)
    smooth = refreshed['corrected_soft'].astype(float)
    bucket = [min(b-a,12-b+a) for b in range(12) for a in range(b+1)]
    gap = np.sqrt(h**2 @ np.eye(7)[bucket])
    features = dict(raw=h, line=angle[:,None], local=local[:,None],page=page[:,None],
                    remove_lean=h-predict(lean,h,qq,gg), remove_weight=h-predict(weight,h,qq,gg),
                    prediction=pred, residual=h-pred, gap=gap, same_samples=h,
                    resid_soft=smooth-predict(all_hints,smooth,qq,gg),
                    **{k:v.astype(float) for k,v in refreshed.items()})
    # Последующие диагностики по followup.md.
    edge = {r['p']: float(r['median']) for r in read(D/'edges.tsv')}
    frame = np.array([edge[t['p']] for t in records])
    slopes_out = {}
    for r,pg,ed in zip(records,page,frame):
        slopes_out[r['p']] = dict(p=r['p'], line=pg, frame=ed,
                                  residual=np.arctan(pg)-np.arctan(ed))
    write('slopes.tsv',list(slopes_out.values()))
    features['frame'] = np.arctan(frame[:,None])
    features['page_minus_frame'] = np.arctan(page[:,None])-features['frame']
    position = np.column_stack((lean,location,[float(t['confidence']) for t in records]))
    color = np.column_stack((x[:,114:117],x[:,122:125],x[:,129]))
    for tag, clues in dict(box=x[:,127:129],color=color,position=position,bg=x[:,122:125],
                           position_bg=np.column_stack((position,x[:,122:125])),
                           allbutbox=np.column_stack((position,color,weight))).items():
        features['remove_'+tag] = h-predict(clues,h,qq,gg)
    z, samples, ix, ctx = changes(features,gg,groups,records)
    write('samples.tsv', samples)
    rows, detail = [], []
    for name,val in z.items():
        for s,(fb,fl) in val.items():
            detail.append(dict(method=name,sheet=s,dFB=fb,dFL=fl))
        for sub,keep in [('all',lambda s:True),('open',lambda s:s not in ('A4','C4','D4','E4','F4','G4','M5','T6')),
                         ('herb',lambda s:s[0] in HERB),('MT',lambda s:s[0] in 'MT'),
                         ('strict',lambda s:s!='T2')]:
            rows.append(dict(method=name,subset=sub,**stats({s:v for s,v in val.items() if keep(s)})))
    write('summary.tsv', rows)
    write('detail.tsv', detail)
    print('Таблица составлена',flush=True)
    draws = []
    for key in ('raw','residual'):
        random = shuffle(features[key],groups,ix,ctx)
        for i in range(REPS):
            draws.append(dict(method=key, rep=i+1, **stats({s:v[i] for s,v in random.items()})))
    write('shuffle.tsv', draws)


if __name__ == '__main__':
    main()
