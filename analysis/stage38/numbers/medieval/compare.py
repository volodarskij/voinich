"""Два признака количественной записи в рукописях. Python 3 и NumPy."""
import csv
import gzip
import hashlib
from pathlib import Path
import re
from itertools import combinations
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
import numpy as np

HERE = Path(__file__).resolve().parent
HIST = HERE.parents[2] / 'stage35' / 'history'
sys.path.insert(0, str(HERE.parents[1]))
sys.dont_write_bytecode = True
import iv

N = 4999
SEED = 384710
DIGITS = {i*'i'+end:i+1 for i in range(4) for end in ('i', 'j')}
def series(prefix):
    return {prefix+i*'i'+'n':i+1 for i in range(4)}

def save(name, header, rows):
    with (HERE/name).open('w', encoding='utf-8', newline='') as f:
        out = csv.writer(f, delimiter='\t', lineterminator='\n')
        out.writerow(header.split())
        out.writerows(rows)

def tei(book):
    source = next(r for r in csv.DictReader((HIST/'sources.tsv').read_text().splitlines(), delimiter='\t') if r['id']==book)
    raw = gzip.decompress((HIST/'raw'/f'{book}.xml.gz').read_bytes())
    assert hashlib.sha256(raw).hexdigest()==source['sha256']
    body = ET.fromstring(raw).find('.//{*}body')
    # Сначала восстанавливаем строки в физическом порядке, не склеивая соседние редакторские слои.
    lines = defaultdict(list)
    page = line = None
    def visit(node):
        nonlocal page, line
        tag = node.tag.split('}')[-1]
        if tag in ('note','am','del','fw','listTranspose'):
            return
        if tag=='pb':
            page, line = node.attrib['n'], None
        if tag=='lb':
            line = node.attrib['n']
        if tag=='g' and node.get('ref')=='#verbar':
            return
        if line and node.text:
            lines[page,line].append(node.text)
        for child in node:
            visit(child)
            if line and child.tail:
                lines[page,line].append(child.tail)
    visit(body)
    assert len(lines)==len(body.findall('.//{*}lb'))
    for (p,l), parts in lines.items():
        text = unicodedata.normalize('NFC',''.join(parts).lower().replace('ı','i'))
        words = re.findall(r'1/2|\w+',text)
        if words:
            yield p,l,words

def zl(join=False, q=None, book="ZL"):
    for r in iv.read(book,join):
        if not r.kind.startswith('P') or (q and r.q!=q):
            continue
        words=[]
        for i,w in enumerate(r.words):
            if i and r.cuts[i-1] in ('<->','<~>'):
                words.append('')
            words.append(w)
        yield r.p,str(r.line),words

def maximum(ids, vals, pages, change, vocab_size):
    # За раз меняются только соседи, поэтому известны значения и стороны листов.
    if not len(ids):
        return 0,-1
    counts = np.bincount(ids,minlength=vocab_size)
    last = np.zeros(vocab_size, dtype=np.int32)
    last[ids] = np.arange(len(ids))
    ok = np.zeros(vocab_size, dtype=bool)
    np.logical_or.at(ok,ids,pages != pages[last[ids]])
    if change:
        multi = np.zeros(vocab_size, dtype=bool)
        np.logical_or.at(multi,ids,vals != vals[last[ids]])
        ok &= multi
    counts[~ok] = 0
    best = int(counts.argmax())
    return int(counts[best]),best if counts[best] else -1

def score(label, rows, key, index):
    valid, positions = defaultdict(list), []
    freq = Counter()
    for page,line,words in rows:
        for i,w in enumerate(words):
            if not w:
                continue
            if w not in key:
                valid[page].append(w)
                continue
            v=key[w]
            freq[v]+=1
            right = words[i+1] if i+1<len(words) else ''
            third = words[i+2] if i+2<len(words) else ''
            if not right or right in key:
                continue
            step = key.get(third,0)==v+1
            positions.append((page,line,i+1,w,v,right,third,step))
    positions.sort(key=lambda hit: hit[0])
    vocab=sorted(set(w for words in valid.values() for w in words))
    code={w:i for i,w in enumerate(vocab)}
    folios={p:i for i,p in enumerate(valid)}
    pages=np.array([folios[h[0]] for h in positions],dtype=np.int32)
    vals=np.array([h[4] for h in positions],dtype=np.int32)
    ids=np.array([code[h[5]] for h in positions],dtype=np.int32)
    steps=np.array([h[7] for h in positions],dtype=bool)
    rng = np.random.default_rng(SEED+index)
    sims=np.empty((N,len(ids)),dtype=np.int32)
    # Выборка без возвращения из всех остальных слов той же стороны.
    for p, n in Counter(h[0] for h in positions).items():
        pool=np.array([code[w] for w in valid[p]],dtype=np.int32)
        assert len(pool)>=n
        at=np.where(pages==folios[p])[0]
        sims[:,at] = rng.permuted(np.broadcast_to(pool,(N,len(pool))),axis=1)[:,:n]
    output, examples=[], []
    for label2,mask,change in [('мера',np.ones(len(ids),dtype=bool),True),('связка',steps,False)]:
        v,p=vals[mask],pages[mask]
        observed,best=maximum(ids[mask],v,p,change,len(vocab))
        null=np.fromiter((maximum(sample,v,p,change,len(vocab))[0] for sample in sims[:,mask]), dtype=int)
        rate=f'{observed/len(p):.5f}' if len(p) else '—'
        prob=(1+np.count_nonzero(null>=observed))/(N+1)
        hits=np.where(mask & (ids==best))[0]
        assert len(hits)==observed
        output.append([label,label2, sum(freq.values()), *(freq[k] for k in range(1,5)),len(p),
                       vocab[best] if best>=0 else '—',observed,len(set(pages[hits])),rate,
                       f'{null.mean():.3f}',int(np.quantile(null,.95,method='higher')),f'{prob:.4f}' if len(p) else '—'])
        for i in hits:
            page,line,pos,w,val,x,third,step=positions[i]
            examples.append([label,label2,page,line,pos,w,x,third if step and not change else ''])
    return output,examples

def inspect_pairs():
    """Описательная проверка после выбора примеров, включая вторую транслитерацию IT."""
    rows=[]
    for label,lines,key in [('W1',tei('w1'),DIGITS),('Wo2',tei('wo2'),DIGITS),
                            ('ZL',zl(),series('da')),('IT',zl(book='IT'),series('da'))]:
        for page,line,w in lines:
            for i,j in combinations([i for i,t in enumerate(w) if t in key],2):
                if '' in w[i:j] or w[i+1] in key:
                    continue
                if j==i+2:
                    rows.append([label,'между',page,line,key[w[i]],key[w[j]],w[i+1],' '.join(w[i:j+1])])
                if j+1<len(w) and w[j+1]==w[i+1]:
                    rows.append([label,'после',page,line,key[w[i]],key[w[j]],w[i+1],' '.join(w[i:j+2])])
    save('pairs.tsv','текст повтор сторона строка первое второе слово_X фрагмент', rows)
    manifest=[]
    for path in [HERE/'plan.md',iv.FILES['ZL'],iv.FILES['IT'],Path(iv.__file__)]:
        manifest.append([path.name,hashlib.sha256(path.read_bytes()).hexdigest()])
    save('checksums.tsv','файл sha256',manifest)

def main():
    inspect_pairs()
    runs=[
      ('W1',tei('w1'),DIGITS),('Wo2',tei('wo2'),DIGITS),
      ('ZL_dan',zl(),series('da')),('ZL_an',zl(),series('a')),
      ('ZL_n',zl(),series('')),('ZL_i',zl(),{'i'*v:v for v in range(1,5)}),
      ('ZL_dan_Q20',zl(q='T'),series('da')),('ZL_dan_слитно',zl(join=True),series('da'))]
    results, examples=[], []
    for k,(label,rows,key) in enumerate(runs):
        data,ex=score(label,rows,key,k)
        results.extend(data)
        examples.extend(ex)
        print(*data,sep='\n',flush=True)
    save('scores.tsv','текст проверка всего знач_1 знач_2 знач_3 знач_4 позиций слово_X максимум сторон доля средний_макс_перестановок 95проц p',results)
    save('hits.tsv','текст проверка сторона строка позиция первая_запись слово_X вторая_запись',examples)

if __name__=='__main__':
    main()
