# -*- coding: utf-8 -*-
"""
САМОКРИТИКА: не артефакт ли EVA низкая энтропия h2?
EVA дробит писцовые знаки: 'iin'=i,i,n; 'ch' может быть один знак; виселицы-бенчи cth и т.д.
Пересчитываем условную энтропию символа под РАЗНЫМИ токенизациями (склейками в 'один знак')
и сравниваем с латынью/финским под ТОЙ ЖЕ логикой. Если склейка подымает h2 Войнича к
языковому уровню — 'барьер' частично артефакт транслитерации.
"""
import re, json, collections, math, os, unicodedata
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"

def voy_tokens():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w]

# схемы токенизации: список мультиглифов, склеиваемых в один символ
SCHEMES={
 'raw (EVA как есть)': [],
 'бенчи+виселицы': ['cth','ckh','cph','cfh','ch','sh'],
 '+минимы (iin/ain/in/ee)': ['cth','ckh','cph','cfh','ch','sh','aiin','aiir','aiil','ain','air','iin','iir','in','eee','ee'],
 'максимальная склейка': ['qokeedy','qokedy','qokaiin','chedy','shedy','cth','ckh','cph','cfh','ch','sh',
                          'aiin','aiir','aiil','ain','air','iin','iir','in','eee','ee','dy','ol','or','al','ar',
                          'ok','ot','od','qo'],
}

def tokenize(w, multi):
    ml=sorted(multi,key=len,reverse=True); out=[];i=0
    while i<len(w):
        for m in ml:
            if w.startswith(m,i): out.append(m);i+=len(m);break
        else: out.append(w[i]);i+=1
    return out

def h2_units(tokens, multi):
    # поток единиц с разделителем-словом
    seq=[]
    for w in tokens:
        seq.extend(tokenize(w,multi)); seq.append('·')
    ctx=collections.Counter(); gram=collections.Counter()
    for i in range(len(seq)-2):
        ctx[(seq[i],seq[i+1])]+=1; gram[(seq[i],seq[i+1],seq[i+2])]+=1
    tot=sum(gram.values())
    H=-sum((c/tot)*math.log2(c/ctx[g[:2]]) for g,c in gram.items())
    alph=len(set(seq))
    return H, alph, len(seq)

def lang_h2(name):
    raw=open(os.path.join(REF,name+'.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    t=re.sub(r'[^a-z]',' ',t); words=[w for w in t.split() if w][:6000]
    return h2_units(words,[])

def main():
    voy=voy_tokens()
    print("Условная энтропия h2 (бит/единица) под разными токенизациями:\n")
    print(f"{'схема':32s} {'h2':>6} {'алфавит':>8} {'длина потока':>13}")
    for name,multi in SCHEMES.items():
        H,alph,n=h2_units(voy,multi)
        print(f"  {name:30s} {H:6.2f} {alph:8d} {n:13d}")
    print("\nЯзыки (raw char, та же метрика) для сравнения:")
    for L in ['latin','finnish','german']:
        H,alph,n=lang_h2(L)
        print(f"  {L:30s} {H:6.2f} {alph:8d} {n:13d}")
    print("\nВывод: если склейка Войнича НЕ дотягивает h2 до языков (~2.8-3.7) —")
    print("низкая энтропия НЕ артефакт EVA, барьер реален. Если дотягивает — критика верна.")

if __name__=='__main__':
    main()
