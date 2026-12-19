"""Standardize internal suffix counts to the observed line-final strata."""
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

out = Path(__file__).resolve().parent
sys.path.insert(0, str(out.parent))
from source import read, write

cats = ['m','i+m','in','iin','n*','r','i+r','l','i+l','y','d','g','s','o','rest']
sets = dict(M=[0,1], N=[2,3,4], R=[5,6], L=[7,8], IN=[2,3],
            RL=[5,6,7,8], RIN=[5,6,2,3], RLN=[5,6,7,8,2,3,4],
            NR=[2,3,4,5,6], iin_or_r=[3,5], NL=[2,3,4,7,8])
exact = 'hand lang ill s'


def cat(t):
    if t in cats:
        return cats.index(t)
    return {'m':1, 'n':4, 'r':6, 'l':8}.get(t[-1], 14)


def words(book='ZL', join=False, endpoint=False, clean=False):
    for row in read(book, join):
        if row.kind not in ('P0', 'P1') or len(row.words) < 5 or row.end != endpoint:
            continue
        for j, w in enumerate(row.words[1:], 1):
            adjacent = row.cuts[j-1:j+1]
            if not w or any(c.startswith('<') or (clean and c == ',') for c in adjacent):
                continue
            t = re.search('i*.$', w)[0]
            s = w[:-len(t)]
            yield dict(p=row.p, q=row.q, ill=row.ill, lang=row.lang, hand=row.hand,
                       s=s, k=len(s), z=s[-1:], w=w, t=t, c=cat(t),
                       pos=len(row.words)-1-j, name=row.name, start=row.start,
                       n=len(row.words), kind=row.kind)


def cmp(data, keys, target=0, ctrl='inside', influence=None, minctrl=1):
    """Use target counts as weights. Unmatched targets are outside the estimand."""
    groups = defaultdict(lambda: [[], []])
    pages = {p:i for i, p in enumerate(sorted(set(r['p'] for r in data)))}
    nt0 = nm0 = 0
    for r in data:
        j = r['pos']
        if j == target:
            typ = 0
            nt0 += 1
            nm0 += r['c'] < 2
        elif ((ctrl == 'inside' and j > target) or (ctrl == 'middle' and j >= 2)
              or (ctrl == 'near' and j == target + 1)):
            typ = 1
        else:
            continue
        groups[tuple(r[k] for k in keys.split())][typ].append((pages[r['p']], r['c']))

    t = np.zeros(len(cats))
    b = t.copy()
    cl = np.zeros((len(pages), len(cats)))
    weight = np.zeros(len(pages))
    nc = ng = 0
    for tar, con in groups.values():
        if not tar or len(con) < minctrl:
            continue
        ng += 1
        nc += len(con)
        tp, tc = np.array(tar).T
        cp, cc = np.array(con).T
        f = len(tc) / len(cc)
        pred = np.bincount(cc, minlength=len(cats)) / len(cc)
        t += np.bincount(tc, minlength=len(cats))
        b += pred * len(tc)

        # Page influence includes uncertainty in both controls and treated counts.
        np.add.at(cl, (tp, tc), 1)
        np.add.at(cl, tp, -pred)
        np.add.at(weight, tp, 1)
        np.add.at(cl, (cp, cc), -f)
        np.add.at(cl, cp, pred*f)

    nt = sum(t)
    assert nt > 0 and abs(nt - sum(b)) < 1e-8
    d = (t-b) / nt
    cl = (cl - weight[:,None]*d) / nt
    assert np.max(abs(cl.sum(0))) < 1e-8

    def row(label, ix):
        d1 = d[ix].sum()
        err = 1.96 * np.linalg.norm(cl[:,ix].sum(1))
        if influence is not None:
            influence[label] = dict(zip(pages, cl[:,ix].sum(1)*100))
        return dict(outcome=label, nt=int(nt), nt_all=nt0, nm=int(t[:2].sum()),
                    nm_all=nm0, nc=nc, ng=ng, npages=int(sum(weight > 0)),
                    seen=int(t[ix].sum()), expected=round(b[ix].sum(),2),
                    pct=round(100*t[ix].sum()/nt,3), base=round(100*b[ix].sum()/nt,3),
                    delta=round(100*d1,3), lo=round(100*(d1-err),3), hi=round(100*(d1+err),3))

    indices = {c:[i] for i,c in enumerate(cats)} | sets
    ans = {c:row(c,ix) for c,ix in indices.items()}
    for label, ix in indices.items():
        if 0 in ix or 1 in ix:
            continue
        ans['M+'+label] = row('M+'+label, [0,1]+ix)
        ans['m+'+label] = row('m+'+label, [0]+ix)
    return ans


def main():
    z = list(words())
    configs = [('ZL',z), ('joined',list(words(join=True))), ('clear',list(words(clean=True))),
               ('IT',list(words('IT'))), ('end',list(words(endpoint=True))),
               ('P0',[r for r in z if r['kind']=='P0']), ('near',z), ('penult',z), ('middle',z)]
    for a in ['a','o','da','qoka','ota','oka','cha','ra']:
        configs.append(('s='+a, [r for r in z if r['s']==a]))
    for a in ['a','o']:
        configs.append(('z='+a, [r for r in z if r['z']==a]))
    for a in ['A','B']:
        configs.append(('lang='+a, [r for r in z if r['lang']==a]))
    results = []
    for name, data in configs:
        keys_list = ['p', 'p k', 'p k z', exact, 'p s']
        if name in ('ZL','z=a'):
            keys_list.extend(['name','name k','name s','p k start'])
        for keys in keys_list:
            a = cmp(data, keys, int(name=='penult'), name if name in ('near','middle') else 'inside')
            results.extend(dict(sample=name, match=keys, **r) for r in a.values())
    write(out/'debit.tsv', results)
    # Keep all accepted ZL targets, including those missing an exact control.
    baseline = defaultdict(list)
    for r in z:
        if r['pos']:
            baseline[tuple(r[k] for k in exact.split())].append(r)
    audit = []
    for r in z:
        if r['pos']:
            continue
        ref = baseline[tuple(r[k] for k in exact.split())]
        counts = {label:sum(c['c'] in ix for c in ref) for label,ix in sets.items()
                  if label in ('M','N','R','L')}
        audit.append(dict(**r, n_ref=len(ref), **counts,
                          first_example=ref[0]['name']+' '+ref[0]['w'] if ref else ''))
    write(out/'finals.tsv', audit)


if __name__ == '__main__':
    main()
