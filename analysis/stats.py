# -*- coding: utf-8 -*-
"""
Статистическая характеризация корпуса Войнича.
Считает: длины слов, Zipf, энтропии h0/h1/h2 и условную h2|1, top-слова,
сравнение A vs B. Пишет отчёт в stats_report.txt (UTF-8).
"""
import json, math, collections

CORPUS = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
REPORT = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\stats_report.txt"

def load():
    with open(CORPUS, encoding='utf-8') as f:
        d = json.load(f)
    return d['lines']

def clean_tokens(lines, lang=None):
    out=[]
    for ln in lines:
        if lang and ln['lang']!=lang: continue
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            out.append(w)
    return out

def word_len_stats(tokens):
    lens=[len(w) for w in tokens]
    n=len(lens); mean=sum(lens)/n
    var=sum((l-mean)**2 for l in lens)/n
    dist=collections.Counter(lens)
    return mean, var**0.5, dist, n

def char_entropy(tokens, order):
    """Условная энтропия символа при данных (order-1) предыдущих символах.
    Слова склеиваем через разделитель '.' чтобы учесть границы."""
    text='.'.join(tokens)+'.'
    if order==0:
        alph=set(text)
        return math.log2(len(alph))
    ctx=collections.Counter()
    joint=collections.Counter()
    for i in range(len(text)-order+1):
        c=text[i:i+order-1]
        j=text[i:i+order]
        ctx[c]+=1
        joint[j]+=1
    H=0.0; total=sum(joint.values())
    for j,cj in joint.items():
        c=j[:-1]
        p_j=cj/total
        p_cond=cj/ctx[c]
        H-= p_j*math.log2(p_cond)
    return H

def zipf_slope(tokens):
    freq=collections.Counter(tokens)
    ranked=sorted(freq.values(), reverse=True)
    # log-log регрессия по рангам 1..min(1000)
    import math as m
    xs=[]; ys=[]
    for r,f in enumerate(ranked[:1000],1):
        xs.append(m.log10(r)); ys.append(m.log10(f))
    n=len(xs); sx=sum(xs); sy=sum(ys)
    sxx=sum(x*x for x in xs); sxy=sum(x*y for x,y in zip(xs,ys))
    slope=(n*sxy-sx*sy)/(n*sxx-sx*sx)
    return slope, ranked[:15], len(freq)

def report(lines, out):
    L=[]
    def p(*a):
        s=' '.join(str(x) for x in a); L.append(s)
    allt=clean_tokens(lines)
    A=clean_tokens(lines,'A'); B=clean_tokens(lines,'B')
    p("="*60)
    p("СТАТИСТИКА КОРПУСА ВОЙНИЧА (ZL 3b, EVA)")
    p("="*60)
    for name,toks in [("ВЕСЬ ТЕКСТ",allt),("Currier A",A),("Currier B",B)]:
        p("\n----", name, "----")
        mean,sd,dist,n=word_len_stats(toks)
        p(f"Токенов: {n}  Типов: {len(set(toks))}  T/T: {len(set(toks))/n:.3f}")
        p(f"Средняя длина слова: {mean:.2f} (sd {sd:.2f})")
        distr=' '.join(f"{k}:{dist[k]}" for k in sorted(dist))
        p(f"Распределение длин: {distr}")
        h0=char_entropy(toks,0); h1=char_entropy(toks,1)
        h2=char_entropy(toks,2); h3=char_entropy(toks,3)
        p(f"Энтропия символов: h0={h0:.2f}  h1={h1:.2f}  h2(усл)={h2:.2f}  h3(усл)={h3:.2f}")
        slope,top,vocab=zipf_slope(toks)
        p(f"Zipf наклон (ранги 1-1000): {slope:.3f}")
        freq=collections.Counter(toks)
        p("Топ-15 слов: "+', '.join(f"{w}({c})" for w,c in freq.most_common(15)))
        hapax=sum(1 for w,c in freq.items() if c==1)
        p(f"Hapax legomena (частота 1): {hapax} = {100*hapax/len(freq):.1f}% словаря")
    p("\n"+"="*60)
    p("ОРИЕНТИРЫ ДЛЯ СРАВНЕНИЯ (символьная условная энтропия h2, бит):")
    p("  Английский ~3.3-3.6 | Латынь ~3.7 | Voynich заметно НИЖЕ")
    p("  Низкая h2 => жёсткая внутрисловная структура (мало 'свободы' у символа)")
    p("="*60)
    text='\n'.join(L)
    with open(out,'w',encoding='utf-8') as f: f.write(text)
    print(text)

if __name__=='__main__':
    report(load(), REPORT)
