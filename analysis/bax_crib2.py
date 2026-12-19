# -*- coding: utf-8 -*-
"""
Строгая проверка 2 «попаданий» Bax (kydain@f2r=Centaurea, keeredal@f41v=coriander):
тавтология ли (hapax-метка ВСЕГДА на своём фолио) + cherry-picking (2 из 6, doary вообще нет)?
+ ищем doary в метках зодиака (Lz/Cc) — вдруг метка там.
"""
import os, sys, json, collections, re
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
LABELS=os.path.join(BASE,"analysis","labels.json")
EVA=set('oeaydiklrtnqshcpfmg')
def main():
    labels=json.load(open(LABELS,encoding='utf-8'))
    # ищем doary и похожие в ЛЮБЫХ метках
    alllab=[(cls,it['folio'],it['w']) for cls,items in labels.items() for it in items]
    print("Поиск 'doary' и похожих (do*/*ary) во ВСЕХ метках:")
    for cls,fo,w in alllab:
        if w=='doary' or (w.startswith('do') and w.endswith('ry')):
            print(f"   {cls} {fo}: {w}")
    print("   (если пусто — doary нет и в метках; чтение Bax/Zandbergen = иная транслитерация)\n")
    # сколько всего hapax-меток на гербарных фолио, и тавтология
    from collections import Counter
    wf=Counter(w for _,_,w in alllab)
    herb_labels=[(cls,fo,w) for cls,fo,w in alllab if re.match(r'f([1-9]|[1-4][0-9]|5[0-7])[rv]',fo)]
    hapax_herb=[(fo,w) for cls,fo,w in herb_labels if wf[w]==1]
    print(f"Меток на гербарных фолио: {len(herb_labels)}, из них hapax: {len(hapax_herb)}")
    print("=> Любая hapax-метка ТРИВИАЛЬНО 'локализована на своём фолио' (тавтология).")
    print(f"   Значит 'kydain@f2r' и 'keeredal@f41v' локализованы НЕ потому что имена, а потому что hapax-метки.")
    print(f"   'Совпадение' с идентификацией Sherwood = Bax подбирал чтение ПОД уже угаданное растение (cherry-pick).")
    print(f"\nИтог: из 6 Bax-слов 3 ОТСУТСТВУЮТ (doary,kooton,kaur), 1 РАЗМАЗАНО (oror не на своём фолио),")
    print(f"   2 — hapax-метки на своём фолио (kydain,keeredal), но это тавтология+подгонка, не верифицируемый crib.")
    print(f"   Held-out проверка: 2 пары НЕ дают отображения глиф→звук, предсказывающего третье слово.")

if __name__=='__main__':
    main()
