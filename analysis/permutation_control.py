# -*- coding: utf-8 -*-
"""
РЕШАЮЩИЙ КОНТРОЛЬ (по критике статистика): циркулярна ли 'генерация даёт тематичность'?
Генератор пишет, идя по листам в РЕАЛЬНОМ порядке и копируя из окна реальных слов —
значит тематичность он мог УНАСЛЕДОВАТЬ, а не породить.
Тест: сгенерировать при РЕАЛЬНОМ порядке листов vs при СЛУЧАЙНО ПЕРЕСТАВЛЕННОМ порядке.
Если secJS генератора рушится при перестановке — тематичность была унаследована => мой
вывод 'порождение объясняет тематичность' ЦИРКУЛЯРЕН.
"""
import json, collections, random, statistics, math, re
random.seed(5)
from gen_battery import load, generate, secJS, compute

def permute_folio_order(lines):
    """перемешать ПОРЯДОК листов (блоки строк одного фолио двигаем целиком)."""
    by=collections.OrderedDict()
    for fo,lang,ws in lines: by.setdefault(fo,[]).append((fo,lang,ws))
    blocks=list(by.values()); random.shuffle(blocks)
    return [row for b in blocks for row in b]

def main():
    lines=load()
    real_sec=secJS(lines)
    print(f"secJS реального текста: {real_sec:.3f}")
    print("\nГенератор при РЕАЛЬНОМ vs ПЕРЕСТАВЛЕННОМ порядке листов:")
    real_order=[secJS(generate(lines)) for _ in range(5)]
    perm_order=[secJS(generate(permute_folio_order(lines))) for _ in range(5)]
    ro=statistics.mean(real_order); po=statistics.mean(perm_order)
    print(f"  secJS(генератор | реальный порядок):   {ro:.3f} ± {statistics.pstdev(real_order):.3f}")
    print(f"  secJS(генератор | переставленный):      {po:.3f} ± {statistics.pstdev(perm_order):.3f}")
    print(f"  падение: {ro-po:+.3f}")
    print("\nИнтерпретация:")
    if ro-po>0.05:
        print("  >> ТЕМАТИЧНОСТЬ ГЕНЕРАТОРА РУШИТСЯ при перестановке => она была УНАСЛЕДОВАНА")
        print("  из реального порядка листов. Мой вывод 'порождение объясняет тематичность'")
        print("  ЦИРКУЛЯРЕН. Тематичность реального текста остаётся необъяснённой => след смысла жив.")
    else:
        print("  секДж генератора держится и без реального порядка => тематичность реально")
        print("  порождается локальностью, вывод устоял.")

if __name__=='__main__':
    main()
