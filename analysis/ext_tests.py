# -*- coding: utf-8 -*-
"""
Дожимаем ещё две гипотезы тем же солвером:
 A) АБДЖАД: язык без гласных. Убираем гласные из эталона И из Войнича
    (по Сухотину: o,e,a,y), решаем подстановку на согласном скелете.
 B) VERBOSE: группы глифов = одна буква. Перекодируем Войнич в единицы
    (qo, ch, sh, ee, aiin, ain, ol, or, dy, edy, ...), решаем подстановку.
Если какая-то гипотеза верна — скор подскочит к языковому (~-2.7).
"""
import re, math, collections, os, random, json
from verify_lang import clean, LM, REF
from subsolver import make_windows, score_mapping, hillclimb, tri_logp_avg
random.seed(99)
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

def vtokens(lang=None):
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [w for ln in d['lines'] if (not lang or ln['lang']==lang)
            for w in ln['words'] if '?' not in w and '*' not in w]

def lm_from(name,strip_vowels=False,n=3):
    raw=open(os.path.join(REF,name+'.txt'),encoding='utf-8',errors='ignore').read()
    c=clean(raw); c=c[len(c)//10:len(c)//10+400000]
    if strip_vowels:
        c=re.sub(r'[aeiou]','',c); c=re.sub(r'\s+',' ',c)
    return LM(c,n), c

# ---------- A) АБДЖАД ----------
def abjad_test():
    print("="*60); print("A) АБДЖАД (согласный скелет)")
    toks=vtokens()
    s=' '.join(toks)[:60000]
    s=re.sub(r'[oeay]','',s)          # убрать 'гласные' по Сухотину
    s=re.sub(r'\s+',' ',s).strip()
    alpha=sorted(c for c,n in collections.Counter(s).items() if c!=' ' and n>=30)
    s=''.join(c if (c in alpha or c==' ') else '' for c in s)
    s=re.sub(r'\s+',' ',s)[:40000]
    print(f"  согласных-символов: {len(alpha)} -> {alpha}")
    for name in ['latin','italian','german']:
        lm,c=lm_from(name,strip_vowels=True)
        selfsc=tri_logp_avg(lm,c[:20000])
        sc,mp=hillclimb(s,lm,alpha,list('bcdfghjklmnpqrstvwxyz'),restarts=4,iters=3000)
        print(f"  [{name}-abjad] лучший {sc:.3f} (цель ~{selfsc:.2f})  "
              f"{'ЯЗЫК!' if sc>selfsc+0.4 else 'нет сигнала'}")

# ---------- B) VERBOSE ----------
UNITS=['qokeedy','qokedy','qokain','qokaiin','chedy','shedy','qoke','qot','qok','qo',
       'aiin','ain','aiir','air','ee','eee','ch','sh','cth','ckh','cph','cfh',
       'dy','edy','ol','or','al','ar','ok','ot','od','y','o','e','a','d','l','r',
       's','k','t','p','f','n','m','i','g']
UNITS=sorted(set(UNITS),key=len,reverse=True)
SYM="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
def tokenize_units(w):
    out=[];i=0
    while i<len(w):
        for u in UNITS:
            if w.startswith(u,i): out.append(u);i+=len(u);break
        else: out.append(w[i]);i+=1
    return out
def verbose_test():
    print("="*60); print("B) VERBOSE (группа глифов = буква)")
    toks=vtokens()
    unit_seq=[]
    for w in toks[:9000]:
        unit_seq.extend(tokenize_units(w)); unit_seq.append(' ')
    # частые единицы -> символы
    fr=collections.Counter(u for u in unit_seq if u!=' ')
    top=[u for u,_ in fr.most_common(24)]           # <=24 единиц под 24 буквы
    u2s={u:SYM[i] for i,u in enumerate(top)}
    s=''.join(u2s.get(u,'') if u!=' ' else ' ' for u in unit_seq)
    s=re.sub(r'\s+',' ',s)[:40000]
    alpha=sorted(set(s)-{' '})
    print(f"  единиц-символов: {len(alpha)} (из топ-единиц: {top[:12]}...)")
    for name in ['latin','italian','german']:
        lm,c=lm_from(name)
        selfsc=tri_logp_avg(lm,c[:20000])
        sc,mp=hillclimb(s,lm,alpha,list('abcdefghijklmnopqrstuvwxyz'),restarts=4,iters=3000)
        print(f"  [{name}-verbose] лучший {sc:.3f} (цель ~{selfsc:.2f})  "
              f"{'ЯЗЫК!' if sc>selfsc+0.4 else 'нет сигнала'}")

if __name__=='__main__':
    abjad_test(); verbose_test()
