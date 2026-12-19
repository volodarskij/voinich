# -*- coding: utf-8 -*-
"""Интерлинеарный СТРУКТУРНЫЙ разбор реальной страницы (верифицируемо).
Каждое слово -> [префикс|ядро|суффикс] + функция (служ./контент) + диалект.
Это чтение СТРУКТУРЫ, не смысла. Смысловой глосс добавляется отдельно с пометкой."""
import json, re
from reader import classify, segment, WORD_RE
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

def page(folio):
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [ln for ln in d['lines'] if ln['folio']==folio]

def render(folio):
    lines=page(folio)
    print(f"########## {folio} — структурный интерлинеар ##########")
    print(f"(лог: [преф|ядро|суф]  ф=частота в корпусе; СЛ=служебное, КН=контентное)\n")
    for ln in lines:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if not ws: continue
        print(f"--- строка {ln['line']} (Currier {ln['lang'] or '?'}) ---")
        print("EVA: "+'.'.join(ws))
        parts=[]
        for w in ws:
            c=classify(w)
            role={'служебное':'СЛ','контентное':'КН','обычное':'··'}[c['role']]
            parts.append(f"{w}=[{c['pre'] or '∅'}|{c['core'] or '∅'}|{c['suf'] or '∅'}]{role}")
        # печать по 4 в ряд
        for i in range(0,len(parts),4):
            print("     "+'   '.join(parts[i:i+4]))
        print()

if __name__=='__main__':
    import sys
    render(sys.argv[1] if len(sys.argv)>1 else 'f1r')
