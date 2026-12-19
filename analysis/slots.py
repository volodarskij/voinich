# -*- coding: utf-8 -*-
"""
Позиционный анализ глифов и вывод слотовой грамматики слова Войнича.
Токенизируем EVA-слово в глифы-единицы (лигатуры ch/sh/бенч-виселицы как 1 глиф),
смотрим распределения по позициям, затем тестируем finite-state грамматику.
"""
import json, collections

CORPUS = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

# многобуквенные глифы EVA (порядок важен: длинные сначала)
MULTI = ['cth','ckh','cph','cfh','ch','sh']

def glyphs(word):
    out=[]; i=0
    while i < len(word):
        for m in MULTI:
            if word.startswith(m,i):
                out.append(m); i+=len(m); break
        else:
            out.append(word[i]); i+=1
    return out

def load_tokens(lang=None):
    with open(CORPUS,encoding='utf-8') as f: d=json.load(f)
    out=[]
    for ln in d['lines']:
        if lang and ln['lang']!=lang: continue
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            out.append(w)
    return out

def positional(tokens):
    first=collections.Counter(); last=collections.Counter()
    second=collections.Counter(); penult=collections.Counter()
    allg=collections.Counter()
    for w in tokens:
        g=glyphs(w)
        if not g: continue
        first[g[0]]+=1; last[g[-1]]+=1
        allg.update(g)
        if len(g)>1: second[g[1]]+=1; penult[g[-2]]+=1
    return first,second,penult,last,allg

def show(name,cnt,n,topn=14):
    print(f"  {name}: ", ', '.join(f"{g}={100*c/n:.1f}%" for g,c in cnt.most_common(topn)))

def main():
    for lang in [None,'A','B']:
        toks=load_tokens(lang)
        n=len(toks)
        first,second,penult,last,allg=positional(toks)
        print("="*66)
        print("ЯЗЫК:", lang or "ВЕСЬ", f"| токенов {n}")
        show("Первый глиф",first,n)
        show("Второй глиф",second,n)
        show("Предпоследний",penult,n)
        show("Последний глиф",last,n)
        # доля слов, начинающихся с q / o / бенча / виселицы
        gq=sum(1 for w in toks if w and w[0]=='q')
        print(f"  Слов на q-: {100*gq/n:.1f}% | на o-: {100*sum(1 for w in toks if w[:1]=='o')/n:.1f}%"
              f" | на бенч(ch/sh)-: {100*sum(1 for w in toks if glyphs(w)[0] in ('ch','sh'))/n:.1f}%")
        # доля слов, кончающихся на -y / -n(iin/ain) / -l / -r / -m / -s / -d
        endy=sum(1 for w in toks if w.endswith('y'))
        endn=sum(1 for w in toks if w.endswith('n'))
        print(f"  Слов на -y: {100*endy/n:.1f}% | на -n(iin/ain): {100*endn/n:.1f}%"
              f" | на -l: {100*sum(1 for w in toks if w.endswith('l'))/n:.1f}%"
              f" | на -r: {100*sum(1 for w in toks if w.endswith('r'))/n:.1f}%")

if __name__=='__main__':
    main()
