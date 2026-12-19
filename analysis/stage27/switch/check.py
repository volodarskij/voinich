"""Stage 27. Recheck stages 24 and 26, Python 3.9+, standard library only."""
import csv, hashlib, json, math, re, random
from collections import Counter, defaultdict
from itertools import chain
from pathlib import Path
from statistics import mean, pstdev

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
ZL = ROOT / "data/ZL3b-n.txt"
IT = BASE.parent / "IT2a-n.txt"
LEGACY = ROOT / "analysis/corpus.json"
EVA = re.compile(r'[oeaydiklrtnqshcpfmg]+')
EO = re.compile(r'(ch|sh)([eo])')
ALL = re.compile(r'(ch|sh)(?=(.|$))')
HEADER = re.compile(r'^<(f\d+[rv]\d?)>\s*(.*)')
P0 = re.compile(r'^<(f\d+[rv]\d?)\.(\d+),.P0>\s*(.*)')
TABLES = defaultdict(list)


def output(table, **row):
    TABLES[table].append({k: round(v, 6) if isinstance(v, float) else v for k,v in row.items()})


def read_ivtff(path):
    meta, pages = {}, defaultdict(list)
    for s in path.read_text(encoding='utf8').splitlines():
        m = HEADER.match(s)
        if m:
            tags = dict(re.findall(r'\$([A-Z])=(\w)', m[2]))
            meta[m[1]] = tuple(tags.get(tag, '-') for tag in 'QILH')
        m = P0.match(s)
        if not m:
            continue
        # Only P0. Preserve uncertain word positions, so filtering does not create neighbours.
        t = re.sub(r'<![^>]*>|<[%$]>', '', m[3])
        t = re.sub(r'<[-~]>', '.', t)
        t = re.sub(r'\[.*?\]', '?', t).replace('{', '').replace('}', '')
        words = [w if EVA.fullmatch(w) else '' for w in re.split(r'[.,\s]+', t.strip('., '))]
        pages[m[1]].append(words)
    return meta, pages


def legacy(meta):
    data = json.loads(LEGACY.read_text(encoding='utf8'))
    pages = defaultdict(list)
    for line in data['lines']:
        f = line['folio']
        assert (line['lang'] or '-', data['folios'][f]['hand'] or '-') == meta[f][2:]
        pages[f].append([w for w in line['words'] if w and '?' not in w and '*' not in w])
    return pages


def words(lines):
    return [w for w in chain.from_iterable(lines) if w]


def near(a,b):
    if len(a) == len(b):
        return sum(x != y for x,y in zip(a,b)) <= 1
    if abs(len(a) - len(b)) != 1:
        return False
    if len(a) > len(b):
        a,b = b,a
    return any(a == b[:i]+b[i+1:] for i in range(len(b)))


def tv(a,b):
    return sum(abs(a[k]/sum(a.values()) - b[k]/sum(b.values())) for k in sorted(a.keys()|b.keys()))/2


def hand_metrics(lines):
    first, inside = Counter(), Counter()
    hit = den = 0
    for row in lines:
        if row and row[0]:
            first[row[0][0]] += 1
        inside.update(w[0] for w in row[1:-1] if w)
        for a,b in zip(row,row[1:]):
            if a and b:
                hit += near(a,b)
                den += 1
    tokens = words(lines)
    return dict(tokens=len(tokens), lines=len(lines), qo=mean(int(x.startswith('qo')) for x in tokens),
                edy=mean(int(x.endswith('edy')) for x in tokens), laafu=tv(first,inside),
                adjacent=den, ed1=hit/den)


def hand_check(source, pages, meta):
    groups = defaultdict(list)
    for f,lines in pages.items():
        q,section,lang,hand = meta[f]
        if hand!='-' and lang!='-' and words(lines):
            groups[hand+lang].append(f)
    for group, pp in sorted(groups.items()):
        for subset in ['all','herbal','nonherbal']:
            ff = [f for f in pp if subset == 'all' or (meta[f][1]=='H') == (subset=='herbal')]
            if ff:
                output('hands', source=source, group=group, subset=subset, pages=len(ff),
                       quires=''.join(sorted({meta[f][0] for f in ff})),
                       **hand_metrics([line for f in ff for line in pages[f]]))
    return {g:[line for f in ff for line in pages[f] if any(line)] for g,ff in groups.items()}


def js(a,b):
    ca,cb = Counter(a),Counter(b)
    # Jensen–Shannon in bits; samples have equal length.
    return sum(n*math.log2(2*n/(ca[w]+cb[w])) for c in (ca,cb) for w,n in c.items())/(2*len(a))


def js_check(source, groups):
    rng = random.Random(27)
    for g,h in [('2B','3B'), ('2B','2B'), ('3B','3B'), ('5B','5B')]:
        x,y = groups[g], groups[h]
        if g==h:
            x,y = x[:len(x)//2], x[len(x)//2:]
        a,b = words(x),words(y)
        if min(len(a),len(b)) < 400:
            continue
        draws = [js(rng.sample(a,400),rng.sample(b,400)) for _ in range(250)]
        output('js', source=source, groups=g+'-'+h, left=len(a), right=len(b),
               mean_bits=mean(draws), sd_bits=pstdev(draws))


def events(pages):
    result = defaultdict(list)
    for f,lines in pages.items():
        for w in words(lines):
            if not EVA.fullmatch(w):
                continue
            seq = EO.findall(w)
            if seq:
                result[f].append((w, EO.sub(r'\1X', w), seq))
    return result


def counts(events, di='both', exclude=None, mode='occurrence'):
    e = o = 0
    for w,template,seq in events:
        if exclude is not None and template in exclude:
            continue
        vals = [v for d,v in seq if di=='both' or d==di]
        if mode == 'exclusive':
            vals = list(set(vals)) if len(set(vals)) == 1 else []
        e += vals.count('e')
        o += vals.count('o')
    return e,o


def ratio(pair):
    return pair[0]/sum(pair) if sum(pair) else None


def rates(source, pages, meta, ev, mode):
    pairs = {f:counts(entries, mode=mode) for f,entries in ev.items()}
    for f,(e,o) in pairs.items():
        q,section,lang,hand = meta[f]
        ch,sh = counts(ev[f],'ch'), counts(ev[f],'sh')
        den = sum(len(ALL.findall(w)) for w in words(pages[f]) if EVA.fullmatch(w))
        output('pages', source=source, mode=mode, page=f, quire=q, section=section, lang=lang,
               hand=hand, e=e, o=o, r=ratio((e,o)), all_after=den, che=ch[0], cho=ch[1], she=sh[0], sho=sh[1])
    for n in (15,20):
        groups = defaultdict(list)
        for f,p in pairs.items():
            if sum(p)<n:
                continue
            q,section,lang,hand = meta[f]
            for group in ['all',lang,hand+lang]:
                groups[group].append(f)
        for group,ff in sorted(groups.items()):
            vals = [ratio(pairs[f]) for f in ff]
            ch,sh = [[ratio(counts(ev[f], di)) for f in ff if sum(counts(ev[f],di))] for di in ('ch','sh')]
            raw = [counts(ev[f])[0]/sum(len(ALL.findall(w)) for w in words(pages[f]) if EVA.fullmatch(w)) for f in ff]
            output('rates', source=source, mode=mode, min_eo=n, group=group, pages=len(ff),
                   physical_leaves=len({re.match(r'f\d+',f)[0] for f in ff}), mean_r=mean(vals), sd_r=pstdev(vals),
                   fraction_e_all=mean(raw), ch_r=mean(ch), sh_r=mean(sh), mid=sum(0.4<=x<=0.6 for x in vals))
    return {f:p for f,p in pairs.items() if sum(p)>=20}


def cross_validation(source, meta, ev, pairs):
    # Each fold learns a threshold using only pages outside one whole quire.
    # Novelty exclusion is stronger than excluding identical words, since e/o variants are collapsed.
    labeled = [f for f in pairs if meta[f][2] in ('A','B')]
    folds = sorted({meta[f][0] for f in labeled})
    metrics = defaultdict(list)
    for q in folds:
        train = [f for f in labeled if meta[f][0]!=q]
        test = [f for f in labeled if meta[f][0]==q]
        seen = {t for f, events in ev.items() if meta[f][0]!=q for _,t,_ in events}
        for di in ('both','ch','sh'):
            means = [mean(ratio(counts(ev[f],di)) for f in train if meta[f][2]==l and sum(counts(ev[f],di))) for l in 'AB']
            threshold = mean(means)
            assert means[0]<means[1]
            for subset, exclude in [('all',None),('new',seen)]:
                for f in test:
                    e,o = counts(ev[f],di,exclude)
                    pred = ('B' if ratio((e,o))>=threshold else 'A') if e+o else '-'
                    true = meta[f][2]
                    output('predictions', source=source, quire=q, digraph=di, subset=subset, page=f,
                           truth=true, threshold=threshold, e=e, o=o, prediction=pred)
                    metrics[di,subset].append((q,f,true,pred,e+o))
    for (di,subset),rows in metrics.items():
        for n in (1,5):
            sel = [r for r in rows if r[-1]>=n]
            correct = [sum(p==l for q,f,t,p,_ in sel if t==l) for l in 'AB']
            denom = [sum(t==l for q,f,t,p,_ in sel) for l in 'AB']
            recalls = [x/y if y else None for x,y in zip(correct,denom)]
            output('scores', source=source, digraph=di, subset=subset, min_test=n,
                   eligible=len(rows), evaluated=len(sel), hit_A=correct[0], n_A=denom[0], hit_B=correct[1], n_B=denom[1],
                   accuracy=sum(correct)/len(sel), balanced=mean(recalls) if None not in recalls else None,
                   quires=len({r[0] for r in sel}), errors=' '.join(f for q,f,t,p,_ in sel if t!=p))


def strata(source, pages, meta, ev, pairs):
    # Post-hoc check. Within hand 1, Currier A, restrict by illustration and quire.
    predictions = {r['page']:r for r in TABLES['predictions'] if r['source']==source and
                   r['digraph']=='both' and r['subset']=='all'}
    groups = defaultdict(list)
    motifs = defaultdict(lambda: defaultdict(Counter))
    for f,(e,o) in pairs.items():
        q,sec,lang,hand = meta[f]
        if lang in ('A','B'):
            for _,t,seq in ev[f]:
                if len(seq)==1:
                    motifs[lang][t][seq[0][1]] += 1
        if (lang, hand) != ('A','1') or sec not in ('H','P'):
            continue
        group = sec+'_'+(q if q in ('O','S') else 'outside')
        groups[group].append(f)
        for _,t,seq in ev[f]:
            if len(seq)==1:
                motifs[group][t][seq[0][1]] += 1
    for g,ff in groups.items():
        ts = words([row for f in ff for row in pages[f]])
        wrong = [f for f in ff if predictions[f]['prediction']!='A']
        output('hand1A',source=source,stratum=g, pages=len(ff),
               leaves=len({re.match(r'f\d+',f)[0] for f in ff}),mean_r=mean(ratio(pairs[f]) for f in ff),
               fraction_edy=mean(int(w.endswith('edy')) for w in ts),tokens=len(ts),
               at_or_above_half=sum(ratio(pairs[f])>=0.5 for f in ff),
               errors=len(wrong),wrong_pages=' '.join(wrong))
    for a,b in [('B','A'),('H_O','H_outside'),('P_O','H_O'),('P_S','P_O'),('P_S','H_outside'),('P_O','H_outside')]:
        x,y = motifs[a], motifs[b]
        shared = sorted(x.keys()&y.keys())
        nx = {t:sum(x[t].values()) for t in shared}
        ny = {t:sum(y[t].values()) for t in shared}
        wt = {t:min(nx[t],ny[t]) for t in shared}
        total = sum(wt.values())
        p = sum(wt[t]*x[t]['e']/nx[t] for t in shared)/total
        q = sum(wt[t]*y[t]['e']/ny[t] for t in shared)/total
        def raw(z, keys):
            return sum(z[t]['e'] for t in keys)/sum(sum(z[t].values()) for t in keys)
        output('matched',source=source, left=a, right=b, templates=len(shared), weight=total,
               raw_left=raw(x,x), raw_right=raw(y,y), raw_difference=raw(x,x)-raw(y,y),
               shared_diff=raw(x,shared)-raw(y,shared),
               left_e=p,right_e=q,difference=p-q)


def main():
    for path in (LEGACY,ZL,IT):
        output('sources', path=path.relative_to(ROOT), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    meta,zl = read_ivtff(ZL)
    it_meta,it = read_ivtff(IT)
    assert all(it_meta[f] == meta[f] for f in it)
    overlap = []
    for name,pages in [('corpus',legacy(meta)),('ZL_P0',zl),('IT_P0',it)]:
        groups = hand_check(name, pages, meta)
        js_check(name, groups)
        ev = events(pages)
        pairs = rates(name,pages,meta,ev,'occurrence')
        rates(name,pages,meta,ev,'exclusive')
        if name == 'corpus':
            assert len(pairs)==182
        else:
            overlap.append(pairs)
        cross_validation(name,meta,ev,pairs)
        strata(name,pages,meta,ev,pairs)
    a,b = overlap
    for f in a:
        if f in b:
            x,y = ratio(a[f]), ratio(b[f])
            output('comparison',page=f, zl=x, it=y, absolute_gap=abs(x-y), opposite=int((x>=.5)!=(y>=.5)))
    for name,rows in TABLES.items():
        with (BASE/(name+'.tsv')).open('w',encoding='utf-8',newline='') as handle:
            out = csv.DictWriter(handle,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
            out.writeheader()
            out.writerows(rows)
    print('Общие страницы',len(TABLES['comparison']),'по разные стороны 0.5',sum(r['opposite'] for r in TABLES['comparison']))
    print('Среднее |ZL – IT|',round(mean(r['absolute_gap'] for r in TABLES['comparison']), 4))


if __name__=='__main__':
    main()
