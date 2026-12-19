# -*- coding: utf-8 -*-
"""
ВНЕШНЯЯ ЗАЦЕПКА (LJS 419, voynichportal): итал. Apuleius-травник XV в. шифрует метки растений
«monk's cipher» — КАЖДАЯ ГЛАСНАЯ → следующая согласная: a->b, e->f, i->l, o->p, u->x.
Обратимо, даёт «недогласованный» вид. Это ДРУГОЙ механизм, чем абджад (опущенные гласные),
который мы тестировали. Практика документирована в эпоху/ареале/жанре Войнича.

ГИПОТЕЗА: войничские метки гербария = monk's-зашифрованные латинские названия растений.
ТЕСТ (фингерпринт): применяем monk's cipher к 131 названию Pseudo-Apuleius, сравниваем
распределение с войничскими метками:
 - доля «гласных-подобных» символов (в monk's-выходе гласных ПОЧТИ НЕТ);
 - длины; буквенный профиль.
Если войничские метки НЕ похожи на monk's-выход (у Войнича много o/e/a) — метки НЕ monk's-шифр.
Если ПОХОЖИ — сильная зацепка, дальше искать отображение EVA->лат. и обратный шифр.
"""
import os, sys, json, collections, statistics, io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
EVA=set('oeaydiklrtnqshcpfmg')

MONK={'a':'b','e':'f','i':'l','o':'p','u':'x'}
def monk(w): return ''.join(MONK.get(c,c) for c in w)

def vowel_frac(words, vowset):
    allc=''.join(words);
    return sum(1 for c in allc if c in vowset)/len(allc) if allc else 0

def main():
    # 131 латинских названий Apuleius из ref_herbal.json (поле name)
    ref=json.load(open(os.path.join(BASE,"analysis","ref_herbal.json"),encoding='utf-8'))
    names=[r['name'].split('_')[0] for r in ref]  # базовое латинское имя
    enc=[monk(n) for n in names]
    # войничские метки (гербарий: Lp + все метки на растениях). Возьмём labels.json классы меток
    labels=json.load(open(os.path.join(BASE,"analysis","labels.json"),encoding='utf-8'))
    voy_labels=[it['w'] for cls in ('Lp','Lc','Lf') for it in labels.get(cls,[]) if all(c in EVA for c in it['w'])]
    # плюс общий бегущий текст для сравнения
    d=json.load(open(os.path.join(BASE,"analysis","corpus.json"),encoding='utf-8'))
    voy_text=[w for ln in d['lines'] for w in ln['words'] if w and all(c in EVA for c in w)][:2000]

    print("=== Фингерпринт: monk's-шифр латыни vs войничские метки ===\n")
    LAT_VOW=set('aeiou')
    EVA_VOW=set('oeay')  # гласные-подобные EVA
    print(f"Латинские названия Apuleius (n={len(names)}):")
    print(f"  примеры: {names[:6]}")
    print(f"  доля гласных: {vowel_frac(names,LAT_VOW):.3f}, ср.длина: {statistics.mean(len(n) for n in names):.2f}")
    print(f"\nMonk's-шифр этих названий:")
    print(f"  примеры: {enc[:6]}")
    print(f"  доля ГЛАСНЫХ (a,e,i,o,u) после шифра: {vowel_frac(enc,LAT_VOW):.3f}  <- должна РУХНУТЬ")
    print(f"  (в monk's остаются только исходные a,e иногда; i/o/u ушли в l/p/x)")
    print(f"\nВойничские метки (гербарий/фарма, n={len(voy_labels)}):")
    print(f"  примеры: {voy_labels[:6]}")
    print(f"  доля EVA-гласных (o,e,a,y): {vowel_frac(voy_labels,EVA_VOW):.3f}, ср.длина: {statistics.mean(len(w) for w in voy_labels):.2f}")
    print(f"\nВойничский бегущий текст: доля EVA-гласных: {vowel_frac(voy_text,EVA_VOW):.3f}")

    print("\n=== ВЕРДИКТ ===")
    vm=vowel_frac(enc,LAT_VOW); vv=vowel_frac(voy_labels,EVA_VOW)
    print(f"monk's-выход гласных={vm:.2f}, войнич-метки EVA-гласных={vv:.2f}")
    if vm < 0.12:
        print("monk's-шифр РЕЗКО убивает гласные (текст выглядит согласными-тяжёлым).")
    if vv > 0.30:
        print("=> Войничские метки БОГАТЫ гласными-подобными (o/e/a ~"+f"{vv:.0%}"+") — НЕ похоже на monk's-выход.")
        print("   Метки Войнича НЕ являются monk's-зашифрованными названиями (иначе гласных было бы <12%).")
        print("   LJS 419 = историч. параллель ПРАКТИКИ (шифр меток в травниках XV в.), но не МЕТОД Войнича.")
    else:
        print("=> Войнич-метки согласными-тяжёлые как monk's-выход — ЗАЦЕПКА, искать EVA->лат отображение.")

if __name__=='__main__':
    main()
