"""Пересчитать F, B, L по всем восьми визуальным мерам и проверить их сводку."""
from audit import I, D, ABC, read, write, stats
from collections import defaultdict
import re
import numpy as np


def main():
    sheets = {t['sheet']:t for t in read(D/'pages.tsv') if int(t['complete'])}
    original = {(t['sheet'],t['method']):t for t in read(I/'face.tsv')}
    summary = {(t['subset'],t['method']):t for t in read(I/'side.tsv')}
    measures = dict(hinge=(0,78),hinge_o=(0,78),grid=(78,114),box=(127,129),
                    contrast=(117,122),stroke=(125,127),dark=(114,117),background=(122,125))
    data = defaultdict(dict)
    out = []
    for prefix in ('all','extra'):
        x = np.load(I/(prefix+'.npz'))['x'].astype(float)
        index = defaultdict(list)
        for i,t in enumerate(read(I/(prefix+'.tsv'))):
            index[re.match(r'f\d+[rv]',t['p'])[0],t['g']].append(i)
        for method,(u,v) in measures.items():
            f = x[:,u:v]
            if u>=114:
                f = ((f-f.mean(0))/f.std(0).clip(min=.0001)).clip(-4,4)
            err = []
            for sh,row in sheets.items():
                pages = row['pages'].split(',')
                if not any((pages[0],g) in index for g in ABC):
                    continue
                sims = []
                for g in ('o',) if method=='hinge_o' else ABC:
                    ids = [index[k,g] for k in pages]
                    if not all(ids):
                        continue
                    m = np.stack([f[ix].mean(0) for ix in ids])
                    e = np.array([f[ix].var(0,ddof=1).sum()/len(ix) if len(ix)>1 else 0 for ix in ids])
                    sims.append(e[:,None]+e[None,:]-((m[:,None]-m[None,:])**2).sum(-1))
                mat = np.mean(sims,axis=0)
                F,B,L = mat[0,3]+mat[1,2],mat[0,1]+mat[2,3],mat[0,2]+mat[1,3]
                data[method][sh] = np.array([F-B,F-L])
                actual = original[sh,method]
                assert int(actual['letters'])==len(sims)
                assert [actual['a'],actual['b']] == [k[:-1] for k in pages[::2]]
                err.extend(abs(y-float(actual[tag])) for tag,y in
                           zip(('F','B','L','d'),(F,B,L,mat[1,2]-mat[0,3])))
            assert max(err)<1e-10
            out.append(dict(set=prefix,method=method,n=len(err)//4,max_abs_error=max(err)))
    for method, contrasts in data.items():
        for sub, fn in dict(original=lambda s:s[0] in 'ABCDEFGMT',
                            open=lambda s:s[0] in 'ABCDEFGMT' and s not in 'A4 C4 D4 E4 F4 G4 M5 T6'.split(),
                            strict=lambda s:s[0] in 'ABCDEFGMT' and s!='T2',
                            herb=lambda s:s[0] in 'ABCDEFG',MT=lambda s:s[0] in 'MT',
                            extra=lambda s:s[0] in 'OQS',separate=lambda s:s[0] in 'OQS' and not sheets[s]['shared']).items():
            z = stats({s:v for s,v in contrasts.items() if fn(s)})
            t = summary[sub,method]
            assert z['face']==int(t['face']) and z['n']==int(t['n'])
            for k in ('FB','FL'):
                assert abs(z[k]/z['n']-float(t[k]))<1e-6 and abs(z['p_'+k]-float(t[k+'_p']))<1e-7
    write('verify.tsv',out)


if __name__ == '__main__':
    main()
