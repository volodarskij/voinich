"""Explore differential deficits after a and composition among surviving suffixes."""
import math
from debit import cats, cmp, exact, out, sets, words, write


def run():
    output = []
    contrast = []
    z = list(words())
    variants = [('ZL', z), ('IT', list(words('IT'))), ('joined', list(words(join=True))),
                ('clear', list(words(clean=True))), ('penult', z), ('middle', z), ('near', z),
                ('min10', z), ('end', list(words(endpoint=True)))]
    samples = [('all', range(len(cats))), ('noM', range(2,len(cats))),
               ('NR', sets['NR']), ('RL', sets['RL']), ('NL', sets['NL'])]
    lengths = [('any', lambda r:True), ('short', lambda r:r['k']<=2), ('long', lambda r:r['k']>=3)]
    for name, data in variants:
        data = [r for r in data if r['z']=='a']
        for keys in [exact,'p s','p k']:
            for sample, allowed in samples:
                if name in ('end','near','min10') and sample!='all':
                    continue
                if name=='min10' and keys!=exact:
                    continue
                outcomes = dict(all='M N R L M+N M+R M+NR m in iin r i+r l m+iin m+r m+iin_or_r',
                                noM='N R L in iin i+r r', NR='N R', RL='R L', NL='N L')[sample].split()
                details = {}
                infl = {}
                for group, pred in lengths:
                    selected = [r for r in data if pred(r) and r['c'] in allowed]
                    infl[group] = {}
                    d = cmp(selected, keys, int(name=='penult'),
                            name if name in ('near','middle') else 'inside',
                            infl[group], 10 if name=='min10' else 1)
                    details[group] = d
                    for x in outcomes:
                        output.append(dict(variant=name, match=keys, allowed=sample, length=group, **d[x]))
                for x in outcomes:
                    diff = details['long'][x]['delta']-details['short'][x]['delta']
                    infl1, infl2 = infl['long'][x], infl['short'][x]
                    half = 1.96*math.sqrt(sum((infl1.get(k,0)-infl2.get(k,0))**2
                                              for k in set(infl1)|set(infl2)))
                    contrast.append(dict(variant=name, match=keys, allowed=sample, outcome=x,
                                         long_minus_short=round(diff,3), lo=round(diff-half,3),
                                         hi=round(diff+half,3)))
    write(out/'after_a.tsv',output)
    write(out/'contrast.tsv',contrast)


if __name__ == '__main__':
    run()
