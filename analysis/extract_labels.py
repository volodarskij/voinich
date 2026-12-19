# -*- coding: utf-8 -*-
"""Извлечь подписи (labels) по типам из IVTFF. Это якоря дешифровки:
слова, физически привязанные к конкретным изображениям."""
import re, json, collections
SRC=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ZL3b-n.txt"
OUT=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\labels.json"

locus=re.compile(r'^<(f[0-9]+[rv][0-9]?)\.(\d+[a-z]?)[,;]([@&+*=])(L|C|R)([a-z0-9])>')

def strip(s):
    s=re.sub(r'<[^>]*>','',s)
    s=re.sub(r'\[([^\]:]*)(?::[^\]]*)?\]',r'\1',s)
    s=re.sub(r'\{[^}]*\}','',s)
    s=re.sub(r'@\d+;','?',s)
    return s

def main():
    by=collections.defaultdict(list)
    with open(SRC,encoding='utf-8') as f:
        for line in f:
            m=locus.match(line)
            if not m: continue
            folio,ln,pfx,kind,sub=m.groups()
            typ=kind+sub  # напр. Lz, Lp, Ls, Cc, Ri
            txt=strip(line[m.end():]).replace(',','.')
            words=[w for w in re.split(r'[.\s]+',txt.strip()) if w and '?' not in w]
            for w in words:
                by[typ].append({'folio':folio,'w':w})
    # сводка
    print("Типы подписей (кол-во слов):")
    for t,items in sorted(by.items(),key=lambda x:-len(x[1])):
        ws=[i['w'] for i in items]
        print(f"  {t:4s} n={len(ws):4d}  примеры: {' '.join(ws[:8])}")
    json.dump({t:[i for i in items] for t,items in by.items()},
              open(OUT,'w',encoding='utf-8'),ensure_ascii=False)
    # зодиак и звёзды — отдельно распечатать полностью (главные якоря)
    for t in ['Lz','Ls','Lp']:
        if t in by:
            ws=[i['w'] for i in by[t]]
            print(f"\n=== {t} все слова ({len(ws)}) ===")
            print(' '.join(ws))

if __name__=='__main__':
    main()
