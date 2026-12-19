"""Generate one complete synthetic book from fitted marginal layout distributions."""
import csv, io, json, sys
from pathlib import Path
from collections import Counter
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'neural'))
from experiment import simulate, SEEDS
from model import restore, training_set
from corpus import pages, validate

def signature(p):
    rows = p['lines']
    top = [True]+[bool(b['head'] or a['end']) for a,b in zip(rows,rows[1:])]
    return tuple((head,end,len(row['words'])) for row,head,end in zip(rows,top,top[1:]+[True]))

def histogram(numbers):
    return sorted(Counter(numbers).items())

def draw(rng,hist):
    values,counts=zip(*hist)
    return int(rng.choice(values,p=np.array(counts)/sum(counts)))

def role(head,end):
    return 'single' if head and end else 'first' if head else 'last' if end else 'inside'

def estimate(train,lang):
    assert all(p['q']!='T' for p in train)
    data = [signature(p) for p in train if p['lang']==lang]
    counts = [[0,0] for _ in range(8)]
    sizes = {k:[] for k in ['single','first','inside','last','all']}
    for grid in data:
        age = 0
        for i,(head,end,n) in enumerate(grid):
            age = 1 if head else age+1
            if i+1<len(grid):counts[min(age,8)-1][int(end)]+=1
            sizes[role(head,end)].append(n)
            sizes['all'].append(n)
    mean = sum(b for a,b in counts)/sum(a+b for a,b in counts)
    return dict(lines=histogram(map(len,data)),sizes={k:histogram(v) for k,v in sizes.items()},
                transitions=counts,next_paragraph=[(b+2*mean)/(a+b+2) for a,b in counts])

def design(stats):
    rng = np.random.default_rng(0)
    blank = []
    for lang in 'AB':
        s = stats[lang]
        for i in range(1,17):
            pid = f'{lang.lower()}{i:02d}'
            lines = []
            n = draw(rng,s['lines'])
            age = 1
            for j in range(n):
                head = age==1
                end = j==n-1 or rng.random()<s['next_paragraph'][min(age,8)-1]
                width = draw(rng,s['sizes'][role(head,end)] or s['sizes']['all'])
                lines.append(dict(id=f'{pid}.{j+1}',head=head,end=end,words=['*']*width))
                age = 1 if end else age+1
            blank.append(dict(id=pid,lang=lang,q='T',lines=lines))
    return blank

def render(blank,book):
    text = ['Искусственная книга · LSTM · образец 0']
    plan = []
    for p in blank:
        pid = p['id']
        text.extend(['','',f'[{pid}]'])
        paragraph = 0
        for i,(row,words) in enumerate(zip(p['lines'],book[pid])):
            if row['head']:
                text.append('')
                paragraph+=1
            text.append(' '.join(words))
            plan.append(dict(page=pid,lang=p['lang'],line=i+1,paragraph=paragraph,
                             head=int(row['head']),end=int(row['end']),words=len(words)))
    return '\n'.join(text)+'\n',plan

def tsv(rows):
    stream = io.StringIO()
    out = csv.DictWriter(stream,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
    out.writeheader()
    out.writerows(rows)
    return stream.getvalue()

def summarize(source,ps,lang):
    subset = [p for p in ps if lang=='all' or p['lang']==lang]
    layouts = [signature(p) for p in subset]
    m = len(layouts)
    n = sum(map(len,layouts))
    sizes = [k for grid in layouts for a,b,k in grid]
    h = sum(a for grid in layouts for a,b,k in grid)
    return dict(source=source,lang=lang,pages=m,lines=n,paragraphs=h,slots=sum(sizes),
                mean_lines_page=round(n/m,3),mean_paragraphs_page=round(h/m,3),
                mean_slots_line=round(sum(sizes)/n,3),mean_slots_page=round(sum(sizes)/m,3))

def run(check):
    train = training_set('ZL',0)
    stats = {g:estimate(train,g) for g in 'AB'}
    blank = design(stats)
    assert len(blank)==32 and all(w=='*' for p in blank for r in p['lines'] for w in r['words'])
    net = restore('ZL',0)
    net.requires_grad_(False)
    assert not net.training and SEEDS[0]==0
    book = simulate(net,blank,'ZL',0)[0]
    validate(blank,book)
    assert all(w for rows in book.values() for row in rows for w in row)
    text,plan = render(blank,book)
    assert sum(r['words'] for r in plan)==sum(len(row) for rows in book.values() for row in rows)
    # This point is the first use of any held-out layouts for comparisons.
    valid = [p for p in train if p['lang'] in ('A','B')]
    held = [p for p in pages('ZL') if p['q']=='T']
    assert all(p['lang']=='B' for p in held)
    comparisons = [summarize(s,ps,g) for s,ps in [('train',valid),('free',blank),('held_T',held)]
                   for g in (['B'] if s=='held_T' else ['A','B','all'])]
    signatures = list(map(signature,blank))
    original = set(map(signature,train+held))
    coincident = [p['id'] for p in blank if signature(p) in original]
    print('Distinct synthetic grids',len(set(signatures)), 'matching existing',coincident)
    print(tsv(comparisons))
    files = {'book.json':json.dumps(book,ensure_ascii=False,separators=(',',':'))+'\n',
             'book.txt':text,'layout.tsv':tsv(plan),'sizes.tsv':tsv(comparisons),
             'distributions.json':json.dumps(stats,indent=2)+'\n'}
    for name,value in files.items():
        path = HERE/name
        if check:
            assert path.read_bytes()==value.encode(),name
        else:path.write_text(value)
    print('Verified' if check else 'Generated',len(files),'files')

if __name__=='__main__':run('--check' in sys.argv)
