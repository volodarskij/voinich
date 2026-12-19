"""Independent arithmetic and raw IVTFF cross-check. Standard library only."""
import csv
import math
import re
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path
from statistics import median, mean

HOME = Path(__file__).resolve().parent
VALID = r'[oeaydiklrtnqshcpfmg]+'

def read_table(file):
    with (HOME/file).open(encoding='utf-8', newline='') as inp:
        yield from csv.DictReader(inp, delimiter='\t')

def raw(name):
    """Only keep complete records suitable for aligning across editions.
    Accumulate counts for the separate training sample as a side effect."""
    clean = {}
    counts = defaultdict(Counter)
    for line in (HOME/name).read_text(encoding='utf-8').splitlines():
        if re.match(r'^<f[0-9]+[rv]\d?>', line):
            meta = dict(re.findall(r'\$([A-Z])=(\w)', line))
        found = re.match(r'^<(f\d+[rv]\d?\.\d+),.(P0|L.)?>', line)
        if not found or found[2] is None:
            continue
        key, kind = found.groups()
        if kind == 'P0' and meta.get('L') not in ('A','B'):
            continue
        t = re.sub(r'<![^>]*>|<%>|<\$>|[{}]', '', line[found.end():]).strip()
        x = re.sub(r'\[.*?\]', '?', t).strip('., ')
        if ',' not in t and re.fullmatch(VALID+r'(?:\.'+VALID+r')*', x):
            assert key not in clean, key
            clean[key] = (kind,meta['Q'],x)
        if kind == 'P0':
            # Use dots as the only separator. A soft gap, jump over an
            # illustration or unknown letter invalidates the whole cell.
            cells = x.split('.')
            previous = ''
            for w in cells:
                if not re.fullmatch(VALID, w):
                    previous = ''
                    continue
                q = meta['Q']
                if previous:
                    counts[q][previous+'.'+w[0]] += 1
                counts[q].update(w[i-1:i+1] for i in range(1,len(w)))
                previous = w[-1]
    return clean, counts

def candidates(zl, it):
    for name, (kind, q, x) in zl.items():
        if name not in it:
            continue
        other, _, y = it[name]
        if kind!=other or x.replace('.', '')!=y.replace('.', ''):
            continue
        if kind.startswith('L') and ('.' in x or '.' not in y):
            continue
        # Work in the IT character string. Consume matching letters in order
        # and keep only cells whose outer edges agree in both editions.
        cursor = 0
        for n, segment in enumerate(x.split('.'), 1):
            start = cursor
            for letter in segment:
                if y[cursor]=='.':
                    cursor += 1
                assert y[cursor]==letter
                cursor += 1
            if len(segment)<2 or (start and y[start]!='.') or (cursor<len(y) and y[cursor]!='.'):
                continue
            answer = y[start:cursor].strip('.').replace('.', ' ')
            yield ('P0_exact' if kind=='P0' else 'L_joined', name, str(n)), (segment, answer, q)
        assert cursor==len(y)

def recheck_breaks():
    zl, train = raw('../../data/ZL3b-n.txt')
    it, _ = raw('../stage27/IT2a-n.txt')
    aligned = dict(candidates(zl, it))
    observed = {(r['set'],r['id'],r['zl_position']):r for r in read_table('breaks.tsv')
                if r['set'] in ('L_joined','P0_exact')}
    assert aligned.keys()==observed.keys(), (len(aligned),len(observed), list(aligned.keys()^observed.keys())[:5])
    total = sum(train.values(), Counter())
    result = Counter()
    opened = Counter()
    for key, (w, answer, q) in aligned.items():
        rec = observed[key]
        assert (rec['joined'],rec['reading_IT'],rec['quire']) == (w,answer,q), key
        def doubled(s):
            return 2*(total[s]-train[q][s])+1
        odds = {w[:j]+' '+w[j:]: Fraction(doubled(w[j-1]+'.'+w[j]),doubled(w[j-1:j+1]))
                for j in range(1,len(w))}
        score = max(odds.values())
        best = [p for p in odds if odds[p]==score]
        assert ' / '.join(best)==rec['predicted'], (key,best,rec['predicted'])
        assert math.isclose(math.log2(score),float(rec['odds']),abs_tol=1e-8),key
        if answer.count(' ')==1:
            result[key[0], ('miss' if answer not in best else 'tie' if len(best)>1 else 'hit')] += 1
        if key[0]=='P0_exact' and answer.count(' ')<2:
            if len(best)==1 and score>1:
                class_ = 'exact' if answer==best[0] else ('wrong_place' if answer!=w else 'false_alarm')
            else:
                class_ = 'missed' if answer!=w else 'unchanged'
            opened[class_] += 1
    assert result == {('L_joined','hit'):15,('L_joined','tie'):1,('L_joined','miss'):3,
                      ('P0_exact','hit'):75,('P0_exact','tie'):2,('P0_exact','miss'):12}, result
    assert opened=={'exact':57,'wrong_place':8,'false_alarm':870,'missed':24,'unchanged':6665},opened
    print('IVTFF, rational odds, positions, detection OK',len(observed),'records')

def recheck_ink():
    bank = defaultdict(list)
    cases = []
    for r in read_table('ink.tsv'):
        tag = r['page'],r['last'],r['first']
        if r['P0_exact']=='disputed':
            cases.append((tag,r))
        elif r['P0_exact']:
            bank[tag,r['P0_exact']].append(int(r['mid']))
    assert len(cases)==60
    matched = []
    for tag, r in cases:
        inner, outer = bank[tag,'inside'],bank[tag,'dot']
        if inner and outer:
            a,b,c = median(inner),int(r['mid']),median(outer)
            cut = int(r['cut'])
            word = r['word']
            matched.append([r['id'],r['n'],word[:cut]+' '+word[cut:],*tag[1:],
                            len(inner),len(outer),a,b,c,int(a<b<c)])
    assert len(matched)==17 and sum(x[-1] for x in matched)==11
    assert [median(x[i] for x in matched) for i in (7,8,9)]==[5.5,11,17]
    with (HOME/'matched.tsv').open('w',encoding='utf-8',newline='') as f:
        out = csv.writer(f, delimiter='\t', lineterminator='\n')
        out.writerow('id n IT left right n_inside n_dot inside disputed dot between'.split())
        out.writerows(matched)
    print('Same-panel, same-glyph optical controls OK')

def recheck_table():
    # Compute class sums directly from word fragments. The primary program
    # uses projections of a Gram matrix over all 300 slots.
    groups = defaultdict(list)
    heldout = defaultdict(set)
    locations = {}
    support = defaultdict(list)
    meta = {r['page']:r['bifolio'] for r in read_table('../sha_meaning/page_meta.tsv')}
    expected = {r['id']:r['egypt'] for r in read_table('sequence.tsv')}
    for r in read_table('hist_positions.tsv'):
        if r['sample']!='ZL_10':
            continue
        ident = r['id']
        assert expected[ident]==r['assumed']
        if ident!='empty':
            heldout[r['sign']].add(meta[ident.split('.')[0]])
        if r['active']=='1':
            locations[ident]=r
            groups[r['series']].append(ident)
    centered = {}
    for slots in groups.values():
        features = {}
        middle = Counter()
        for loc in slots:
            w = '^'+locations[loc]['text']+'$'
            fs = {w[a:b] for a in range(len(w)) for b in range(a+1,min(a+3,len(w))+1)}
            features[loc]={k:len(fs)**-.5 for k in fs}
            middle.update(features[loc])
        for loc in slots:
            centered[loc]={k:features[loc].get(k,0)-v/len(slots) for k,v in middle.items()}
            support[locations[loc]['assumed']].append(loc)
    good = 0
    for ident,row in locations.items():
        excluded = heldout[row['sign']]
        usable = {k for k,g in heldout.items() if not (g&excluded)}
        assert len(usable)==int(row['train_signs'])
        scores = {}
        for planet,names in support.items():
            v = sum(sum(x*centered[loc].get(f,0) for f,x in centered[ident].items())
                    for loc in names if locations[loc]['sign'] in usable)/len(usable)
            assert abs(float(row[planet])-v)<1e-8
            scores[planet] = v
        best = [p for p,v in scores.items() if v>=max(scores.values())-1e-10]
        assert len(best)==1 and best[0]==row['predicted']
        good += best[0]==row['assumed']
    assert (good,len(locations))==(52,275)
    p = [(r['probability'],int(r['detected'])) for r in read_table('hist_power.tsv')]
    assert [sum(k for f,k in p if float(f)==v) for v in (1,.5,.25,0)]==[100,100,46,1]
    print('Independent calculation for the historical alignment OK')

def recheck_stars():
    # Direct set intersections instead of the matrix computation.
    rings = defaultdict(list)
    keys = {}
    for r in read_table('slots.tsv'):
        if r['test']!='ZL_manual_rotate':
            continue
        t = '^'+r['text']+'$'
        keys[r['address']] = {t[j:j+k] for k in (1,2,3) for j in range(len(t)-k+1)}
        rings[r['ring']].append(r)
    def sim(u,v):
        x,y = keys[u['address']],keys[v['address']]
        return len(x&y)/math.sqrt(len(x)*len(y))
    def both(sample):
        return [[w for w in sample if w['rays']==digit] for digit in ('8','7')]
    accuracy = []
    for sample in rings.values():
        for u in sample:
            score = 0
            for other in rings.values():
                if other[0]['sheet']!=u['sheet']:
                    pos, neg = both(other)
                    score += mean(sim(u,v) for v in pos) - mean(sim(u,v) for v in neg)
            assert abs(float(u['score'])-score)<1e-8,u
            u['direct'] = score
        outcomes = [v['direct']-w['direct'] for v,w in product(*both(sample))]
        accuracy.append(mean(0.5 if abs(x)<1e-10 else int(x>0) for x in outcomes))
    assert len(accuracy)==17 and abs(mean(accuracy)-0.3933531746)<1e-10
    print('Direct cross-bifolium star scores OK')

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    recheck_breaks()
    recheck_ink()
    recheck_stars()
    recheck_table()
