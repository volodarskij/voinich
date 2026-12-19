# -*- coding: utf-8 -*-
"""
НОВЫЙ ТЕСТ 1: пословная частотная дешифровка.
Гипотеза: каждое слово Войнича = слово языка L (словный шифр 1:1).
Метод: отображаем слово Войнича ранга r -> слово языка L ранга r,
декодируем поток, скорим слово-БИГРАММНОЙ моделью L.
Верификация: реальный порядок должен бить перемешанный (baseline) и
приближаться к само-скору языка. Иначе порядок слов Войнича != языку L.
"""
import re, math, collections, os, random, json, unicodedata
random.seed(5)
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

def clean_words(t):
    t=unicodedata.normalize('NFKD',t.lower())
    t=''.join(c for c in t if not unicodedata.combining(c))
    t=re.sub(r'[^a-z ]',' ',t)
    return t.split()

def wordbigram(words):
    uni=collections.Counter(words)
    bi=collections.Counter(zip(words,words[1:]))
    ctx=collections.Counter(words[:-1])
    V=len(uni)
    def logp(seq):
        tot=0;cnt=0
        for a,b in zip(seq,seq[1:]):
            num=bi.get((a,b),0)+1; den=ctx.get(a,0)+V
            tot+=math.log2(num/den); cnt+=1
        return tot/cnt if cnt else -99
    return uni,logp

def load_lang(name):
    raw=open(os.path.join(REF,name+'.txt'),encoding='utf-8',errors='ignore').read()
    w=clean_words(raw); w=w[len(w)//10:len(w)//10+80000]
    uni,logp=wordbigram(w)
    ranked=[x for x,_ in uni.most_common()]
    return w,uni,logp,ranked

def voynich_stream():
    d=json.load(open(CORPUS,encoding='utf-8'))
    seq=[]
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            seq.append(w)
    return seq

def main():
    vseq=voynich_stream()
    vfreq=collections.Counter(vseq)
    vranked=[w for w,_ in vfreq.most_common()]
    vrank={w:i for i,w in enumerate(vranked)}
    print(f"Войнич: {len(vseq)} токенов, {len(vranked)} типов")
    print("\nПословная частотная дешифровка (слово-биграмм скор, бит; выше=языковее):")
    print(f"{'язык':10s} {'self':>7s} {'Войнич-реал':>12s} {'Войнич-перемеш':>15s} {'сигнал?':>9s}")
    for name in ['latin','italian','german','english']:
        w,uni,logp,ranked=load_lang(name)
        self_sc=logp(w[:20000])
        # отображение по рангу
        def dec(seq):
            return [ranked[vrank[x]] if vrank[x]<len(ranked) else '<unk>' for x in seq]
        real=logp(dec(vseq[:20000]))
        sh=vseq[:20000][:]; random.shuffle(sh)
        shuf=logp(dec(sh))
        sig='ДА' if real>shuf+0.3 and real>self_sc-1.0 else 'нет'
        print(f"{name:10s} {self_sc:7.2f} {real:12.2f} {shuf:15.2f} {sig:>9s}")
    print("\nВывод: если 'Войнич-реал' >> 'перемеш' и близок к 'self' — порядок слов")
    print("Войнича совпадает с языком (словный шифр). Если real≈перемеш — не совпадает.")

if __name__=='__main__':
    main()
