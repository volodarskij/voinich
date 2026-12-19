# -*- coding: utf-8 -*-
"""
Верификационный стенд: символьные n-грамм модели эталонных языков.
Даёт оценку "насколько строка похожа на язык L" (средний log2-prob на символ).
Матрица спутывания доказывает, что модели различают языки.
Используется для проверки любых заявленных отображений глиф->буква:
декодируем Войнич -> строка букв -> скор под каждым языком.
"""
import re, math, collections, os, random, unicodedata
random.seed(0)
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"

def clean(t):
    # снять диакритику через NFKD, оставить только a-z и пробел
    t=unicodedata.normalize('NFKD',t.lower())
    t=''.join(c for c in t if not unicodedata.combining(c))
    t=t.replace('ß','ss').replace('æ','ae').replace('œ','oe')
    t=re.sub(r'[^a-z]',' ',t)
    t=re.sub(r'\s+',' ',t)
    return t

class LM:
    def __init__(self,text,n=3):
        self.n=n
        self.ctx=collections.Counter(); self.gram=collections.Counter()
        for i in range(len(text)-n+1):
            self.ctx[text[i:i+n-1]]+=1; self.gram[text[i:i+n]]+=1
        self.V=27  # a-z + space
    def logp(self,s):
        n=self.n; tot=0.0; cnt=0
        for i in range(len(s)-n+1):
            c=s[i:i+n-1]; g=s[i:i+n]
            num=self.gram.get(g,0)+1; den=self.ctx.get(c,0)+self.V
            tot+=math.log2(num/den); cnt+=1
        return tot/cnt if cnt else -99

def load_models(n=3):
    M={}
    texts={}
    for f in os.listdir(REF):
        if not f.endswith('.txt'): continue
        name=f[:-4]
        raw=open(os.path.join(REF,f),encoding='utf-8',errors='ignore').read()
        c=clean(raw)
        # обрезаем шапки Гутенберга: берём серединный кусок
        c=c[len(c)//10: len(c)//10+300000]
        texts[name]=c
        M[name]=LM(c,n)
    return M,texts

def confusion(M,texts):
    names=sorted(M)
    print("Матрица спутывания (строка=текст языка, значение=скор под моделью-столбцом, бит/симв):")
    print("           "+"  ".join(f"{n[:7]:>8s}" for n in names))
    for tn in names:
        sample=texts[tn][150000:170000]
        row=[M[mn].logp(sample) for mn in names]
        best=names[max(range(len(row)),key=lambda i:row[i])]
        print(f"  {tn[:9]:9s} "+"  ".join(f"{v:8.3f}" for v in row)+f"   -> {best} {'OK' if best==tn else 'MISS'}")
    # случайный baseline
    rnd=''.join(random.choice('abcdefghijklmnopqrstuvwxyz ') for _ in range(20000))
    print("  RANDOM    "+"  ".join(f"{M[mn].logp(rnd):8.3f}" for mn in names))

if __name__=='__main__':
    M,texts=load_models(3)
    confusion(M,texts)
