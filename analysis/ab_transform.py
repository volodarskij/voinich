# -*- coding: utf-8 -*-
"""
R1 (топ-рекомендация команды): решить за ПРЕОБРАЗОВАНИЕ σ: A->B, а не описывать различие.
Внешний якорь: A/B = идентичность писца (палеография, не статистика).
Ищем побуквенную перестановку глифов σ, максимизирующую пересечение словарей:
превращает ли σ A-слова в B-слова? Один шифр/язык двумя конвенциями => есть такое σ.
Нуль: A-vs-A разбиение (должно дать σ≈тождество), случайные σ, генератор.
"""
import json, collections, random, statistics
random.seed(0)
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
def load():
    d=json.load(open(CORPUS,encoding='utf-8')); A=[];B=[]
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            (A if ln['lang']=='A' else B if ln['lang']=='B' else A).append(w)
    return A,B
def apply_sigma(words, sigma):
    return set(''.join(sigma.get(c,c) for c in w) for w in words)
def overlap(Aset_words, Bset, sigma):
    return len(apply_sigma(Aset_words,sigma) & Bset)
def solve_sigma(Awords, Bset, alpha, restarts=6, iters=3000):
    best=-1; bsig=None
    for r in range(restarts):
        perm=alpha[:]; random.shuffle(perm)
        sig={a:perm[i] for i,a in enumerate(alpha)}
        s=overlap(Awords,Bset,sig)
        for _ in range(iters):
            a,b=random.sample(alpha,2); sig[a],sig[b]=sig[b],sig[a]
            n=overlap(Awords,Bset,sig)
            if n>=s: s=n
            else: sig[a],sig[b]=sig[b],sig[a]
        if s>best: best=s; bsig=dict(sig)
    return best,bsig
def main():
    A,B=load()
    # частые типы (чтобы пересечение было осмысленным)
    Af=collections.Counter(A); Bf=collections.Counter(B)
    Awords=[w for w,c in Af.items() if c>=2]
    Bset=set(w for w,c in Bf.items() if c>=2)
    alpha=sorted(set(''.join(A+B)))
    print(f"A-типов(>=2): {len(Awords)} | B-типов(>=2): {len(Bset)} | глифов {len(alpha)}")
    ident=len(set(Awords)&Bset)
    print(f"Пересечение A∩B при σ=тождество: {ident}")
    best,sig=solve_sigma(Awords,Bset,alpha)
    print(f"Максимум пересечения под лучшим σ: {best}")
    # случайные σ baseline
    rnd=[]
    for _ in range(30):
        perm=alpha[:];random.shuffle(perm);sg={a:perm[i] for i,a in enumerate(alpha)}
        rnd.append(overlap(Awords,Bset,sg))
    rm=statistics.mean(rnd); rs=statistics.pstdev(rnd)
    # нуль A-vs-A: разбить A пополам, то же
    random.shuffle(A); A1=[w for w,c in collections.Counter(A[:len(A)//2]).items() if c>=2]
    A2set=set(w for w,c in collections.Counter(A[len(A)//2:]).items() if c>=2)
    aa_ident=len(set(A1)&A2set); aa_best,_=solve_sigma(A1,A2set,alpha,restarts=3,iters=2000)
    print(f"\nСлучайные σ: {rm:.1f} ± {rs:.1f}")
    print(f"Нуль A-vs-A: тождество {aa_ident}, лучший σ {aa_best} (ожидаем: лучший≈тождество, т.к. один язык)")
    print(f"\nИНТЕРПРЕТАЦИЯ:")
    z=(best-rm)/rs if rs else 0
    if best>ident*1.3 and z>4:
        print(f"  >>> Найдено σ, СИЛЬНО увеличивающее A∩B (с {ident} до {best}) — систематическая")
        print(f"      глиф-конвенция A<->B => один шифр, две конвенции. Печатаю σ:")
        print("     ", {k:v for k,v in sig.items() if k!=v})
    else:
        print(f"  Максимум σ ({best}) не превосходит тождество ({ident}) значимо и близок к случайному—")
        print(f"  систематической побуквенной связи A<->B сверх общего словаря нет.")

if __name__=='__main__':
    main()
