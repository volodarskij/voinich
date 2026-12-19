"""Coordinates and trustworthy internal gaps alongside the SHA readings."""
import csv, json, zipfile, re
from collections import Counter, defaultdict
from functools import lru_cache
from chains import BASE, table, read
from scan import SOURCE, BASIC
from shape import MODES, M1
EXPLORER=BASE.parent/'stage30/refs/explorer.zip'
SRC=BASE.parent/'stage38'
ZIP=zipfile.ZipFile(EXPLORER)


@lru_cache(maxsize=3)
def folio(name):
    return json.loads(ZIP.read('data/v1/folio/'+name+'.json'))


@lru_cache(maxsize=None)
def info(p):
    data=folio(p)
    return {k:data[k] for k in ('section','quire','bifolio','hand','leaf','language','service','width','height')}


@lru_cache(maxsize=3)
def corpus(mode):
    return read(mode)


@lru_cache(maxsize=1)
def raw():
    with SOURCE.open(encoding='UTF-8') as fp:
        return {r['locus']:r for r in csv.DictReader(fp,delimiter='\t')}


def text_fields(src,mode):
    text=re.sub(r'<![^>]*>|<[%$]>|<@H=[^>]+>','',src).strip()
    text=re.sub(r'\[[^\]]*\]','?',text).replace('{','').replace('}','')
    if mode=='ZL+':text=text.replace(',','')
    pieces=re.split(r'(<->|<~>|[.,]|\s+)',text.strip('., '))
    return [w if BASIC.fullmatch(w) else '' for w in pieces[::2]], ['']+pieces[1::2]+['']


def paragraphs(mode):
    # Every reader slot, including unreadable slots. End flags apply to the line.
    for name,(k,ws) in corpus(mode).items():
        if not k.startswith('P'):continue
        row=raw()[name]
        pg=row['page']
        seq,gap=text_fields(row[mode[:2]],mode)
        assert seq==ws
        yield pg,name,k,ws,gap


def single_labels(minlen=4,initial='o'):
    stack=[corpus(m) for m in MODES]
    for name,(kind,ws) in stack[0].items():
        if not kind.startswith('L') or len(ws)!=1 or len(ws[0])<minlen or not ws[0].startswith(initial):continue
        if not all(name in r and r[name]==[kind,ws] for r in stack):continue
        yield name.split('.')[0],name,kind,ws[0]


def save_index():
    pages=dict.fromkeys(r['page'] for r in raw().values())
    keys=list(info('f84r'))
    table('page_meta.tsv','page '+' '.join(keys),((p,*info(p).values()) for p in pages))


if __name__=='__main__':save_index()
