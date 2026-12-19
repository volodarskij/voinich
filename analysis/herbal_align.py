# -*- coding: utf-8 -*-
"""
ЛИД ВЕБ-СКАУТА №4: выравнивание ПОСЛЕДОВАТЕЛЬНОСТИ фолио гербария Войнича с порядком
подписанного травника (pseudo-Apuleius / Tractatus de Herbis). Если порядки соответствуют,
получаем привязку фолио→растение (латинское имя) = первый внешний якорь код→смысл.

Метод: Needleman-Wunsch (глобальное выравнивание) двух последовательностей, где символ =
кортеж визуальных признаков (цвет цветка, форма листа, тип корня), стоимость совпадения =
число совпавших признаков. Значимость итогового скора — против НУЛЯ (случайные перестановки
внешнего списка, 1000 тиражей). Успех: реальный порядок совпадает лучше 99% перестановок
=> найденное выравнивание даёт кандидатов «фолио↔растение» для проверки.

Внешний список подаётся файлом analysis/ref_herbal.json:
  [{"name":"artemisia","flower_color":"yellow","leaf_shape":"divided_fine","root_type":"fibrous"}, ...]
(признаки в НАШЕЙ номенклатуре herbal_features.json; неизвестные = null).
"""
import os, sys, json, random
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
FEAT=os.path.join(BASE,"analysis","herbal_features.json")
REF=os.path.join(BASE,"analysis","ref_herbal.json")

FIELDS=["flower_color","flower_shape","leaf_shape","root_type"]

def match_score(a,b):
    s=0
    for f in FIELDS:
        va=a.get(f); vb=b.get(f)
        if va and vb and va not in ('none','none_visible') and vb not in ('none','none_visible'):
            s += 1 if va==vb else -0.3
    return s

def nw(seqA, seqB, gap=-0.5):
    n,m=len(seqA),len(seqB)
    D=[[0]*(m+1) for _ in range(n+1)]
    for i in range(1,n+1): D[i][0]=i*gap
    for j in range(1,m+1): D[0][j]=j*gap
    for i in range(1,n+1):
        for j in range(1,m+1):
            D[i][j]=max(D[i-1][j-1]+match_score(seqA[i-1],seqB[j-1]),
                        D[i-1][j]+gap, D[i][j-1]+gap)
    return D[n][m]

def main():
    if not os.path.exists(REF):
        print(f"НЕТ файла {REF}. Ожидаю список внешнего травника от веб-агента.")
        print("Формат: [{'name':..,'flower_color':..,'leaf_shape':..,'root_type':..}, ...]")
        return
    feat=json.load(open(FEAT,encoding='utf-8'))
    folios=list(feat.keys())
    seqA=[feat[f] for f in folios]
    ref=json.load(open(REF,encoding='utf-8'))
    seqB=ref
    real=nw(seqA,seqB)
    nulls=[]
    for _ in range(1000):
        rb=seqB[:]; random.shuffle(rb); nulls.append(nw(seqA,rb))
    import statistics
    nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls) or 1e-9
    p=sum(1 for v in nulls if v>=real)/len(nulls)
    print(f"Войнич гербарий: {len(seqA)} фолио; внешний травник: {len(seqB)} растений")
    print(f"NW-скор выравнивания: реал={real:.1f} | нуль={nm:.1f}±{nsd:.1f} | z={(real-nm)/nsd:+.2f} | p={p:.3f}")
    if p<0.01:
        print("=> Порядок СОВПАДАЕТ значимо -> извлечь пары фолио↔растение (якорь код→смысл!).")
    else:
        print("=> Порядок НЕ совпадает -> этот травник не источник, якоря нет.")

if __name__=='__main__':
    main()
