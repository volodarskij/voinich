# -*- coding: utf-8 -*-
"""Фингерпринт окситанского (восполняем пробел: его НЕ было в переборе 15 языков, хотя
месяцы зодиака Войнича — окситанские). Сравнение с Войничем и латынью по:
h2, meanlen, TT, доля гласных. Вопрос: приближается ли окситанский к Войничу лучше прочих?
"""
import os, sys, json, math, collections, unicodedata
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
EVA=set('oeaydiklrtnqshcpfmg')

def strip_acc(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn')

def words_from(path):
    txt=strip_acc(open(path,encoding='utf-8',errors='ignore').read().lower())
    return [''.join(c for c in w if c.isalpha()) for w in txt.split() if any(ch.isalpha() for ch in w)]

def voy_words():
    d=json.load(open(os.path.join(BASE,"analysis","corpus.json"),encoding='utf-8'))
    return [w for ln in d['lines'] for w in ln['words'] if w and all(c in EVA for c in w)]

def h2_chars(words):
    s=' '.join(words)
    bi=collections.Counter(zip(s,s[1:])); uni=collections.Counter(s[:-1]); m=sum(bi.values())
    return -sum((c/m)*math.log2(c/uni[a]) for (a,b),c in bi.items()) if m else 0

def fp(name, words):
    words=[w for w in words if w]
    ml=sum(len(w) for w in words)/len(words)
    tt=len(set(words))/len(words)
    allc=''.join(words); vow=sum(1 for c in allc if c in 'aeiou')/len(allc)
    print(f"  {name:14s} n={len(words):6d} h2={h2_chars(words):.2f} meanlen={ml:.2f} TT={tt:.3f} vowel={vow:.3f}")

def main():
    print("Фингерпринт (окситанский восполняет пробел перебора):\n")
    fp("ВОЙНИЧ", voy_words())
    for lang in ("occitan","latin","italian","french"):
        p=os.path.join(BASE,"data","ref",lang+".txt")
        if os.path.exists(p): fp(lang, words_from(p))
    print("\nВойнич: vowel~0.33 (недогласован). Окситанский приближается по длине/TT, но vowel выше?")
    print("Если окситанский ближе Войнича по ВСЕМ 4 осям — усилить его как plaintext-кандидат.")

if __name__=='__main__':
    main()
