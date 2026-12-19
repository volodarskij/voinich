# -*- coding: utf-8 -*-
"""
Шаг A: ЭТАЛОННЫЙ Naibbe (код Greshko, Cryptologia 2025) через нашу батарею.
Берём его собственный шифртекст encrypted/nathist_output_ciphertext_respaced.txt
(Плиний, Naturalis Historia, зашифрован настоящим Naibbe; EVA-глифы, ТОТ ЖЕ алфавит).
Оборачиваем в псевдо-фолио/строки и считаем ту же батарею, что для Войнича.
Вопрос: пробивает ли ОТЛАЖЕННЫЙ шифр наш фронтир h2≈2.3? достигает ли Войнич-1.93?
"""
import os, sys, collections
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
sys.path.insert(0, os.path.join(BASE,"analysis"))
from gen_battery import load, compute, generate, shuffle
REF=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad\naibbe-cipher\encrypted\nathist_output_ciphertext_respaced.txt"

def load_naibbe(path, lines_per_folio=5):
    raw=[l for l in open(path,encoding='utf-8').read().split('\n') if l.strip()]
    out=[]; fi=1; cnt=0
    for l in raw:
        ws=[w for w in l.split() if w and '?' not in w and '*' not in w]
        if not ws: continue
        out.append((f"f{fi}r","A",ws)); cnt+=1
        if cnt%lines_per_folio==0: fi+=1
    return out

def main():
    vlines=load()
    nlines=load_naibbe(REF)
    real=compute(vlines)
    naibbe=compute(nlines)
    import statistics
    gens=[compute(generate(vlines)) for _ in range(3)]
    gm={k:statistics.mean(x[k] for x in gens) for k in real}
    shuf=compute(shuffle(vlines))

    nt=sum(len(ws) for _,_,ws in nlines)
    print(f"Naibbe-эталон (Плиний под шифром Greshko): {nt} токенов, {len(set(w for _,_,ws in nlines for w in ws))} типов\n")
    print("Признак     |  REAL Войнич | NAIBBE-эталон | мой-СЖАТЫЙ | GEN само-цит | SHUF")
    print("-"*80)
    mine={'h2':2.36,'meanlen':8.42,'TT':0.215,'laafu':0.016}  # лучший мой обратимый (шаг B)
    for k in ['h2','meanlen','TT','hapax','adj_ED1','burstiness','secJS','longrange','laafu']:
        mv=f"{mine[k]:7.3f}" if k in mine else "   —   "
        print(f"  {k:9s} | {real[k]:9.3f}    | {naibbe[k]:9.3f}     | {mv}   | {gm[k]:8.3f}   | {shuf[k]:6.3f}")
    print()
    print("РЕШАЮЩИЙ ВОПРОС — h2 (энтропийный барьер):")
    print(f"  REAL Войнич = {real['h2']:.2f} | NAIBBE-эталон = {naibbe['h2']:.2f} | мой лучший шифр = 2.36")
    if naibbe['h2'] <= real['h2']+0.15:
        print(f"  => ЭТАЛОННЫЙ Naibbe ПРОБИВАЕТ фронтир: осмысленный шифр ДОСТИГАЕТ h2 Войнича.")
        print(f"     'барьер' пройден отлаженной верхней схемой -> ciphertext-гипотеза жива.")
    else:
        print(f"  => даже эталонный Naibbe НЕ дотянул (разрыв {naibbe['h2']-real['h2']:+.2f}); фронтир держится.")
    print(f"\n  meanlen: real {real['meanlen']:.2f} vs Naibbe {naibbe['meanlen']:.2f} (мой сжатый 8.42) — чинит ли ДЛИНУ?")
    print(f"  TT:      real {real['TT']:.3f} vs Naibbe {naibbe['TT']:.3f} — совпал?")
    print(f"  laafu:   real {real['laafu']:.3f} vs Naibbe {naibbe['laafu']:.3f} — шифр НЕ моделирует макет (ожидаемо низкий).")

if __name__=='__main__':
    main()
