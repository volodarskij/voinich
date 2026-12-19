"""Check a 10 x 30 external list for contradictions before fitting a key.

Python 3, standard library only.  See README.md for the input format and
interpretation.  Labels are re-read directly from the two raw text files.
"""
import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from itertools import product, zip_longest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = [HERE/'../../data/ZL3b-n.txt',HERE/'../stage27/IT2a-n.txt']
PAIR = ('f72r2.10','f72r2.18')
SIGNS = {'Aries':['f70v1','f71r'],'Taurus':['f71v','f72r1'],'Gemini':['f72r2'],
         'Cancer':['f72r3'],'Leo':['f72v3'],'Virgo':['f72v2'],'Libra':['f72v1'],
         'Scorpio':['f73r'],'Sagittarius':['f73v'],'Pisces':['f70v2']}
PAGES = {p for signs in SIGNS.values() for p in signs}

def source(path):
    rings = defaultdict(list)
    firm = {}
    for raw in path.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^<(f\d+[rv]\d?)\.(\d+),([@&])Lz>\s*(.+)',raw)
        if not m or m[1] not in PAGES:
            continue
        page,num,mark,text = m.groups()
        location = page+'.'+num
        if mark=='@':
            rings[page].append([])
        rings[page][-1].append(location)
        clean = re.sub(r'<![^>]*>|[{}]', '', text).strip().strip('.')
        if re.fullmatch(r'[oeaydiklrtnqshcpfmg]+(?:\.[oeaydiklrtnqshcpfmg]+)*',clean):
            firm[location] = clean.replace('.',' ')
    return rings,firm

def manuscript():
    rings,zl = source(SOURCES[0])
    _,it = source(SOURCES[1])
    strict = {n:s for n,s in zl.items() if it.get(n)==s}
    g = rings['f72r2'][1]
    assert len(g)==15 and g[13]=='f72r2.20'
    g.insert(13,'empty')
    assert (g[3],g[11])==PAIR and all(strict[n]=='okaly' for n in PAIR)
    assert len(strict)==181
    return rings,strict

def arrange(rings,method,order,direction):
    orderings = {}
    for sign,panels in SIGNS.items():
        total = []
        for panel in panels:
            for run in rings[panel][::order]:
                group = run[::direction]
                if method=='paired':
                    mid = (len(group)+1)//2
                    group = [k for col in zip_longest(group[:mid],group[mid:]) for k in col if k]
                total.extend(group)
        assert len(total)==len(set(total))==30
        orderings[sign] = total
    return orderings

def check_format(rows):
    if set(rows)!=set(SIGNS):
        missing = sorted(set(SIGNS)-set(rows))
        extra = sorted(set(rows)-set(SIGNS))
        raise ValueError(f'Проверьте названия знаков. Отсутствуют {missing}. Лишние {extra}.')
    for sign, seq in rows.items():
        if len(seq)!=30 or any(not term.strip() for term in seq):
            raise ValueError(f'{sign} — нужны 30 непустых значений, получено {len(seq)}.')
    return rows

def load_list(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        rows = {}
        for record in csv.reader(f,delimiter='\t'):
            if not record:
                continue
            sign = record[0].strip()
            if sign in rows:
                raise ValueError(f'Повторяется {sign}.')
            rows[sign] = [cell.strip() for cell in record[1:]]
        return check_format(rows)

def historical():
    with (HERE/'historical.txt').open(encoding='utf-8') as f:
        raw = {r['sign']:r for r in csv.DictReader(f,delimiter='\t')}
    out = {}
    for method in ('egypt','ptolemy_web','ptolemy_M6'):
        board = {}
        for sign in SIGNS:
            s = raw[sign]['egypt' if method=='egypt' else 'ptolemy_web']
            if sign=='Libra' and method=='ptolemy_M6':
                s = s[:-2]+'M6'
            board[sign] = list(''.join(g[1]*int(g[2]) for g in re.finditer(r'([A-Z])(\d+)',s)))
        out[method] = check_format(board)
    return out

def assign(orderings,values,shift):
    return {loc:values[sign][(i+shift)%30] for sign,chain in orderings.items()
            for i,loc in enumerate(chain) if loc!='empty'}

def cost(evidence):
    exceptions,pairs = 0,0
    for marks in evidence.values():
        sizes = Counter(marks.values())
        n = len(marks)
        exceptions += n-max(sizes.values())
        pairs += (n*n-sum(k*k for k in sizes.values()))//2
    return exceptions,pairs

def groups(labels):
    out = defaultdict(list)
    for n,label in labels.items():
        out[label].append(n)
    return {w:g for w,g in out.items() if len(g)>=2}

def trial_stream(rings,values,method,fixed=False):
    for order,direction in ([(1,1)] if fixed else product([1,-1],repeat=2)):
        sorting = arrange(rings,method,order,direction)
        for shift in range(1 if fixed else 30):
            yield (order,direction,shift),assign(sorting,values,shift)

def evidence(g,mapping):
    return {w:{n:mapping[n] for n in places} for w,places in g.items()}

def analyze(rings,labels,values,method='linear',fixed=False):
    g = groups(labels)
    results = []
    for settings,mapped in trial_stream(rings,values,method,fixed):
        all_reads = evidence(g,mapped)
        loss,bad = cost(all_reads)
        results.append((loss,bad,settings,all_reads))
    best = min(results,key=lambda r:r[:2])
    return dict(order=method,classes=len({c for v in values.values() for c in v}),
                usable=len(labels),repeated_types=len(g),repeated_positions=sum(map(len,g.values())),
                trials=len(results),compatible=sum(loss==0 for loss,_,_,_ in results),
                best_minimum_exceptions=best[0],conflicts_at_best=best[1],
                example={'block_direction':best[2][0],'within_block':best[2][1],
                         'offset':best[2][2],'repeated_labels':best[3]})

def cli():
    p = argparse.ArgumentParser(description='Проверить одинаковые подписи на десяти рядах по 30 мест.')
    p.add_argument('table',type=Path,help='TSV без шапки. Название знака и 30 значений.')
    p.add_argument('--paired',action='store_true',help='Читать попарно из двух половин ряда.')
    p.add_argument('--fixed',action='store_true',help='Проверить один порядок без поиска сдвига.')
    args = p.parse_args()
    try:
        table = load_list(args.table)
    except (ValueError,OSError) as exc:
        p.error(str(exc))
    result = analyze(*manuscript(),table,'paired' if args.paired else 'linear',args.fixed)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    cli()
