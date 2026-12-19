"""Build the portable notebook from the project sources. Only data is compressed."""
import base64
import hashlib
import json
from pathlib import Path
import zlib

import nbformat as nb
from corpora import load
from pairs import build

HERE = Path(__file__).resolve().parent
NAME = 'Voynich_28_Transformer.ipynb'
cells = []


def md(s):
    cells.append(nb.v4.new_markdown_cell(s.strip()))


def code(s, hide=False):
    cell = nb.v4.new_code_cell(s.strip())
    if hide:
        cell.metadata.update(cellView='form', collapsed=True)
    cells.append(cell)


def module(name):
    return (HERE/(name+'.py')).read_text(encoding='utf8')


def make():
    data = {s: load(s) for s in ('zl','it','latin','shuffle')}
    eo = {s: build(data[s]) for s in ('zl','it')}
    raw = json.dumps([data, eo], separators=(',',':')).encode('ascii')
    compressed = base64.b64encode(zlib.compress(raw, 9)).decode('ascii')
    sha = hashlib.sha256(raw).hexdigest()
    sources = module('boundaries')+'\n'+module('experiment').replace('from boundaries import fit, eo_case\n','')
    report = module('report').replace('from experiment import evaluate\n','')
    version = hashlib.sha256((sources+report+sha).encode()).hexdigest()[:10]
    md("""
# Войнич · 28　Восстановление порядка слов
**Запуск в Colab**　Выберите **Среда выполнения → Выполнить всё** (Ctrl+F9). Подойдёт T4. Данные уже внутри, доступ к Диску и ключи API не нужны. При отсутствии GPU запустится короткая проверка на CPU. Полный опыт использует вычислительные единицы по тарифу выбранной среды.

Два разных слова внутри строки скрыты. Модель получает оба слова и выбирает, какое куда вернуть. Пример из f43v.8 в транскрипции EVA

```
… oteody  [ 1 ]  [ 2 ]  daiin …
          chedy  chody
```

Случайный выбор даёт **50%**. Проверяем, сколько информации о порядке есть в окружении и насколько хорошо справится простая таблица частот на стыках слов. Выбор из двух известных вариантов не устанавливает их перевод.
""")
    code('''#@title 1 · Режим и устройство
import torch
from pathlib import Path
import sys, base64, zlib, hashlib, json
from IPython.display import display, HTML, FileLink
from html import escape

QUICK = False #@param {type:"boolean"}
SAVE_MODELS = True #@param {type:"boolean"}
device = 'cuda' if torch.cuda.is_available() else 'cpu'
short = QUICK or device == 'cpu'
if device == 'cuda':
    print('GPU ·', torch.cuda.get_device_name(0))
    torch.set_float32_matmul_precision('high')
else:
    torch.set_num_threads(3)
    print('CPU · пробный запуск. Для полного выберите Среда выполнения → Сменить среду выполнения → T4 GPU и выполните всё заново.')
print('PyTorch', torch.__version__, '·', '4 прогона × 1 эпоха' if short else '32 прогона × 10 эпох')
''')
    md("""
### Материал
Основные строки P0 с меткой A или B Карриера. Неясные слова сохраняют позицию. [ZL 3b](https://www.voynich.nu/data/ZL3b-n.txt) и [IT 2a](https://www.voynich.nu/data/IT2a-n.txt) представляют одну книгу. Результаты по ним считаются отдельно.

* **latin** — Цезарь, «Галльская война», I–III, подстановка букв с одним фиксированным обратимым ключом, с длинами строк из ZL. Объём меньше, текст не повторяется.
* **shuffle** — те же слова ZL перемешаны внутри страницы, отдельно для первых, последних, единственных и внутренних слов. Это проверка на случайный порядок при сохранении словаря страницы.

Ячейка ниже распаковывает только JSON с подготовленными строками и 103 примерами e/o. Исходный код модели открыт в следующих ячейках.
""")
    code(f'''#@title 2 · Распаковать данные и сверить контрольную сумму
payload = """{compressed}"""
raw = zlib.decompress(base64.b64decode(payload))
assert hashlib.sha256(raw).hexdigest() == "{sha}"
corpora, paired = json.loads(raw)
for source, rows in corpora.items():
    print(f"{{source:8s}}  {{len(rows):4d}} строк  {{sum(bool(w) for _,_,r in rows for w in r):6d}} слов  {{len(set(q for q,_,_ in rows))}} тетрадей")
assert all(len(paired[s])==103 for s in ('zl','it'))
''', True)
    md("""
### Два способа восстановить порядок
Таблица считает, как часто последний символ слова соседствует с первым символом следующего. Трансформер получает символы каждого слова, его позицию и соседние слова, затем рассматривает строку целиком через три слоя двунаправленного внимания. Оба пропуска скрыты одновременно. При перестановке предложенных слов знак оценки должен строго меняться. При равенстве оценок засчитываем половину балла.

Тетради разбиты на четыре группы по объёму. Отложенная группа целиком исключена из обучения. Внутри обучающих строк пары меняются каждую эпоху. На проверке выбрана одна фиксированная пара разных читаемых внутренних слов на подходящую строку. Идентификаторы тетрадей, страниц, A/B и писцов модель не видит.
""")
    code('#@title 3 · Таблица частот и трансформер\n'+sources, True)
    code('#@title 4 · Оценка и сохранение каждого прогона\n'+report, True)
    code('''#@title 5 · Проверка входов и симметрии
for rows in corpora.values():
    assert sorted(''.join(FOLDS)) == sorted(set(q for q,_,_ in rows))
    for f in FOLDS:
        split(rows, f)
example = list(cases(corpora['zl'][:12], random.Random(TEST_SEED)))
x, slots, cand = pack(example, device)
assert (x[slots[:,:,0],slots[:,:,1]] == 28).all()
trial = Restore().to(device).eval()
with torch.no_grad():
    a, b = trial(x, slots, cand), trial(x, slots, cand.flip(1))
    assert torch.allclose(a, -b, atol=1e-4) and torch.isfinite(a).all()
print('Маски и разделение проверены · параметров', sum(p.numel() for p in trial.parameters()))
del trial
''')
    md("""
### Обучение и проверка
Полный опыт обучает модель заново для каждой группы тетрадей, корпуса и двух начальных состояний. Оценки двух запусков усредняются до принятия решения. В пробном режиме отложена только тетрадь T. В журнале после имени запуска идут точность трансформера, точность таблицы и время.

Повторный запуск в той же среде подхватывает завершённые прогоны. Файлы временные. Сохраните нужные веса из папки результатов до отключения среды.
""")
    code(f'''#@title 6 · Обучить и сравнить
from pathlib import Path
tag = 'quick' if short else 'full'
folder = Path.cwd() / f'voynich28_{version}_{{tag}}_{{device}}'
print('Папка результатов', folder)
table = run_grid(corpora, paired, folder, FOLDS[:1] if short else FOLDS,
                 (28,) if short else (28, 73), 1 if short else 10, device, SAVE_MODELS)
if not short:
    assert {{(r['corpus'],r['n']) for r in table if r['task']=='eo'}} == {{('zl',103), ('it',103)}}
''')
    md("""
### Что получилось
**Порядок** — основной опыт. **e/o** — дополнительная проверка в местах, где обе формы одного шаблона встретились на одной странице. Выбрано первое вхождение каждой формы. Они могут стоять в разных строках, хотя обучение проходило внутри одной строки. 103 случая зависимы, поэтому этот опыт носит разведочный характер.

Сравните со случайными 50% и таблицей частот. В последней колонке указано, в скольких тетрадях модель обошла таблицу. Преимущество может объясняться формой слов или их позицией. Само по себе оно не доказывает наличие осмысленной речи, шифра или дальних связей.
""")
    code('''#@title 7 · Итог по отложенным тетрадям
labels = dict(zl='Войнич · ZL', it='Войнич · IT', latin='Латынь под шифром', shuffle='Перемешанный ZL')
title = 'Пробный запуск · одна тетрадь' if short else 'Сводка · 14 тетрадей'
html = f'<h3>{title}</h3><table style="text-align:right"><thead><tr>'
for h in ['Тест','Корпус','Пар','Трансформер','Таблица','Δ, п.п.','Выигрыш']:
    html += f'<th style="padding:8px">{h}</th>'
html += '</tr></thead><tbody>'
for r in table:
    line = ['Порядок' if r['task']=='main' else 'e/o', labels[r['corpus']], r['n'],
            f"{r['accuracy']:.2f}%", f"{r['baseline']:.2f}%", f"{r['delta_pp']:+.2f}",
            f"{r['better_quires']} / {r['quires']}"]
    html += '<tr>'+''.join(f'<td style="padding:8px">{escape(str(v))}</td>' for v in line)+'</tr>'
display(HTML(html+'</tbody></table>'))
print('VOYNICH28', tag, device, json.dumps(table, separators=(',',':')))
''')
    code('''#@title 8 · Скачать метрики и прогнозы
from zipfile import ZipFile, ZIP_DEFLATED
archive = folder.with_suffix('.zip')
with ZipFile(archive,'w',compression=ZIP_DEFLATED) as z:
    for file in sorted(folder.iterdir()):
        if file.suffix in ('.csv','.json'):
            z.write(file, file.name)
print('Метрики и прогнозы', archive.name)
print('Веса .pt хранятся отдельно в папке сеанса.' if SAVE_MODELS else 'Запись весов отключена.')
print('Сохраните нужные файлы и отключите среду, чтобы остановить расход вычислительных единиц.')
if 'google.colab' in sys.modules:
    from google.colab import files
    files.download(str(archive))
else:
    display(FileLink(archive.name))
''')
    for index,c in enumerate(cells,1):
        c.id = f'voynich28-{index:02}'
        c.metadata['id'] = c.id
    doc = nb.v4.new_notebook(cells=cells, metadata=dict(
        accelerator='GPU', colab={'name':NAME, 'gpuType':'T4', 'provenance':[]},
        kernelspec={'display_name':'Python 3', 'name':'python3', 'language':'python'}))
    nb.validate(doc)
    nb.write(doc, HERE/NAME)
    print(NAME, (HERE/NAME).stat().st_size, sha)


if __name__ == '__main__':
    make()
