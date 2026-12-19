"""Проверка 5. Профиль нижних краёв по методу danetki/puzzle, автономно."""
from pathlib import Path
from collections import defaultdict
from math import ceil
import csv, json, re, zipfile
import numpy as np

ROOT = Path(__file__).resolve().parent
ZIP = ROOT.parents[1]/'stage30/refs/explorer.zip'


def pages():
    with zipfile.ZipFile(ZIP) as z:
        for f in sorted(z.namelist()):
            if re.fullmatch(r'data/v1/folio/f\d+[rv]\.json', f):
                d = json.loads(z.read(f))
                if not d['shares_image_with'] and d['panel'] is None:
                    yield d


def profile(d, line, ids, glyphs):
    b = line[4]
    if not b or not b[4] or b[11]:
        return
    h = b[4]
    xx = np.arange(0, d['width'], 5)
    if b[5] and b[7]:
        u = (xx-b[6])/b[7]
        y = b[8]+b[9]*u+b[10]*u*u
    else:
        y = b[0]+b[1]*xx
    mask = np.zeros(len(xx),bool)
    depth = np.zeros(len(xx))
    prev = None
    for k in ids:
        if not glyphs[k]:
            prev = None
        for _, _, box, rank, *_ in glyphs[k]:
            if not box or rank!='T1' or box[0]>=box[2] or box[1]>=box[3]:
                prev = None
                continue
            l, _, r, v = box
            if prev is not None and 0 <= l-prev <= 3*h:
                mask[ceil(prev/5):ceil(l/5)] = True
            span = slice(ceil(l/5), ceil(r/5))
            mask[span] = True
            depth[span] = np.maximum(depth[span], (v-y[span])/h)
            prev = r
    return h, y, mask, np.clip(depth,0,2.5)


def observe():
    for d in pages():
        lines = d['lines']
        ids, glyphs = defaultdict(list), defaultdict(list)
        for k,w in enumerate(d['words']):
            if lines[w[1]][1]=='P':
                ids[w[1]].append(k)
        for g in d['glyphs']:
            glyphs[g[0]].append(g)
        profiles = {i:profile(d,lines[i],ii,glyphs) for i,ii in ids.items()}
        for i,ii in ids.items():
            if not profiles.get(i-1) or not profiles[i] or not lines[i][2] or lines[i][2]!=lines[i-1][2]:
                continue
            h, baseline, *_ = profiles[i]
            hu, upper, mask, depth = profiles[i-1]
            for k in ii[1:-1]:
                w = d['words'][k]
                if not w[6] or w[3]!=w[4] or not re.fullmatch('[a-z]+',w[3] or ''):
                    continue
                for j,(_,g,box,rank,*_) in enumerate(glyphs[k]):
                    if g not in (('k','t') if j else ('k','t','ch','sh')):
                        continue
                    if not j and not w[3].startswith(g):
                        continue
                    if not box or rank!='T1' or box[0]>=box[2] or box[1]>=box[3]:
                        continue
                    x = (box[0]+box[2])/2
                    col = round(x/5)
                    if not 0<=col<len(mask) or baseline[col] <= upper[col]:
                        continue
                    def sample(offset):
                        a,b = [ceil((x+(offset+t)*h)/5) for t in (-.5,.5)]
                        if 0<=a<b<=len(mask):
                            valid = mask[a:b]
                            if valid.mean()>=.75:
                                return depth[a:b][valid].mean()
                    center = sample(0)
                    if center is None:
                        continue
                    for shift in (2,1,3):
                        left,right=sample(-shift),sample(shift)
                        if left is None or right is None:
                            continue
                        yield dict(page=d['folio'],quire=d['quire'],sheet=d['bifolio'],word_id=w[0],
                                   above=lines[i-1][0],word=w[3],glyph_index=j,glyph=g,x=x,h=h,hu=hu,
                                   spacing=(baseline[col]-upper[col])/hu,shift=shift,left=left,
                                   center=center,right=right,D=center-(left+right)/2)


def units(rows,shift):
    pairs=defaultdict(lambda:defaultdict(list))
    for r in rows:
        if r['shift']!=shift:
            continue
        g=r['glyph']
        if g in ('ch','sh'):
            pairs[r['page'],r['word'][2:]][g].append(r)
            tags=[g]
        else:
            tags=['kt_all'] if r['glyph_index'] else ['kt_initial','kt_all']
        for t in tags:
            yield single(t,r,shift)
    for (page,tail),p in pairs.items():
        if not p['sh'] or not p['ch']:
            continue
        a,b=p['sh'],p['ch']
        m,n=len(a),len(b)
        o=single('sh-ch',a[0],shift)
        o.update(tail=tail,n=m+n,nsh=m,nch=n,pairs=m*n,weight=m*n/(m+n))
        for key in ('center','left','right','D'):
            o[key]=np.mean([r[key] for r in a])-np.mean([r[key] for r in b])
        yield o


def single(t,r,shift):
    return dict(test=t,shift=shift,screen='full',page=r['page'],quire=r['quire'],sheet=r['sheet'],
                tail='',n=1,nsh=int(t=='sh'),nch=int(t=='ch'),pairs=0,weight=1,
                **{key:r[key] for key in ('center','left','right','D')})


def stats(units, test, shift, screen='full'):
    selected=[r for r in units if r['test']==test and r['shift']==shift
              and (screen=='full' or r['quire'] not in 'MT')]
    sums=defaultdict(lambda:np.zeros(2))
    for r in selected:
        sums[r['sheet']]+=np.array([r['D'],1])*r['weight']
    a,b=np.array(list(sums.values())).T
    n=len(a)
    rng=np.random.default_rng(6405)
    idx=rng.integers(n,size=(19999,n))
    ci=np.quantile(a[idx].sum(1)/b[idx].sum(1),[.025,.975])
    null=((2*rng.integers(2,size=(99999,n),dtype=np.int8)-1)*a).sum(1)
    p=(1+(null<=a.sum()+1e-12).sum())/100000
    return dict(test=test,shift=shift,screen=screen,sheets=n,pages=len(set(r['page'] for r in selected)),
                groups=len(selected),**{k:sum(r[k] for r in selected) for k in ('n','nsh','nch','pairs')},
                **{k:round(sum(r[k]*r['weight'] for r in selected)/b.sum(),6)
                   for k in ('center','left','right','D')},
                lo=round(ci[0],6),hi=round(ci[1],6),p_less=p)


def save(name,rows):
    with (ROOT/name).open('w',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__=='__main__':
    rows=list(observe())
    assert all(r['sheet'] for r in rows)
    save('windows.tsv',rows)
    groups=[r for j in (2,1,3) for r in units(rows,j)]
    save('matched.tsv',[r for r in groups if r['test']=='sh-ch'])
    result=[stats(groups,t,j,s) for s in ('full','exclude_MT') for j in (2,1,3)
            for t in ('sh-ch','kt_initial','kt_all','ch','sh')]
    save('results.tsv',result)
    print((ROOT/'results.tsv').read_text())
    # После основного расчёта: фиксированная выборка и две отдельные стороны.
    from collections import Counter
    counts=Counter((r['word_id'],r['glyph_index']) for r in rows)
    fixed=[r for r in rows if counts[r['word_id'],r['glyph_index']]==3]
    const=[r for j in (2,1,3) for r in units(fixed,j)]
    diag=[]
    for tag in ('both','left','right'):
        sample=[dict(r,D=r['D'] if tag=='both' else r['center']-r[tag]) for r in const]
        for t in ('sh-ch','kt_initial'):
            for j in (1,2,3):
                row=stats(sample,t,j)
                row['contrast']=tag
                diag.append(row)
    save('diagnostic.tsv',diag)
