"""Produce the reader's edition, with source links in running text."""
from pathlib import Path
import re,csv
HERE=Path(__file__).resolve().parent
NAME='Войнич_написание'
ROOT=HERE.parent.parent

def rows(name):
    with (HERE/(name+'.tsv')).open(encoding='utf-8',newline='') as f:
        out=list(csv.DictReader(f,delimiter='\t'))
    assert out and all(None not in a and None not in a.values() for a in out),name
    return out

LABELS={v['id']:v['label'] for v in rows('labels')}
SOURCES={v['id']:dict(**v,label=LABELS[v['id']]) for v in rows('sources')}
assert set(SOURCES)==set(LABELS) and len(SOURCES)==len(rows('sources'))==len(rows('labels'))
PANELS={v['panel']:v for v in rows('panels')}
REF=re.compile(r'\[@(\w+)\]')
T=(HERE/'narrative.md').read_text(encoding='utf-8')
PRE,*CHAPTERS=T.strip().split('\n## ')
PARTS=[part.split('\n',1) for part in CHAPTERS]
def mdurl(url):
    return url.replace('(','%28').replace(')','%29')
def ref(m):
    s=SOURCES[m[1]]
    return f'[{s["label"]}]({mdurl(s["url"])})'
def inlineurls(s):
    return REF.sub(ref,s.replace('] [@','] · [@'))
def produce():
    toc=['### Содержание','']
    body=[]
    for i,(title,part) in enumerate(PARTS,1):
        aid=f'part-{i:02d}'
        toc.append(f'{i}. [{title}](#{aid})')
        body.extend([f'<a id="{aid}"></a>\n',f'## {title}\n',inlineurls(part.strip())+'\n'])
    toc.append(f'{len(PARTS)+1}. [Реестр источников](#works)')
    toc.extend(['','Для просмотра фотографий и таблиц откройте [локальный атлас](Войнич_написание.html). В комплекте есть [реестр наблюдений](analysis/writing/evidence.tsv) и [указатель панелей](analysis/writing/panels.tsv).',''])
    quick=['### Быстрый доступ к оригиналам','',
           'Для каждого места первая ссылка открывает соответствующий кадр Йеля, вторая — описание в указателе Рене Зандбергена. Для полного указателя см. приложение.','']
    for k in ('f1r','f4r','f8v','f17r','f26r','f34r','f42r','f47r','f57v','f66r','f67r2','f70v1','f78v','f81r','fRos','f86v3','f93r','f94v','f103r','f105r','f112r','f115r','f116v'):
        r=PANELS[k]
        quick.append(f'- [{k}]({r["scan"]}) · [Описание {k}]({r["page_notes"]})')
    works=['','<a id="works"></a>','','## Реестр источников','',
           f'{len(SOURCES)} записей. Включены данные, первичные отчёты, каталоги, научные работы, авторские сообщения, сравнительные исследования и отдельные копии. Число записей не равно числу независимых исследований.','']
    for k,s in SOURCES.items():
        name=s['work'].replace('[',r'\[').replace(']',r'\]')
        works.append(f'**{k}** · {s["author"]} · {s["date"]} · {s["kind"]}  \n[{name}]({mdurl(s["url"])}). {s["location"]}. {s["note"]}\n')
    md='\n'.join([PRE.strip(),'']+toc+body+quick+works)
    assert '[@' not in md
    return md
def write_md(root=ROOT):
    target=root/(NAME+'.md')
    target.write_text(produce(),encoding='utf-8')
    return target
if __name__=='__main__':print(write_md())
