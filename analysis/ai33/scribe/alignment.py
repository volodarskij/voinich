"""Exploratory audit of saved predictions. Never regenerates inputs or fits a model."""
import csv
import json
import zipfile
from collections import defaultdict
import numpy as np
from prepare import HERE, BASE, read


def lookup():
    atlas = defaultdict(list)
    with zipfile.ZipFile(BASE / 'stage30/refs/explorer.zip') as archive:
        for name in sorted(archive.namelist()):
            if '/folio/' not in name or not name.endswith('.json'):
                continue
            obj = json.loads(archive.read(name))
            assert obj['fields']['words'][3:5] == ['ZL3b', 'IT2a']
            for record in obj['words']:
                atlas[record[0].rsplit('.', 1)[0]].append(record)
    return atlas


def report(edition, atlas, emit):
    folder = HERE / edition
    field = {'ZL': 3, 'IT': 4}[edition]
    src = {r.name: r for r in read(edition) if r.kind == 'P0'}
    previous = {}
    last = None
    for name, row in src.items():
        previous[name] = last.name if last and last.p == row.p and last.line+1 == row.line else None
        last = row

    def indexed(name):
        records = atlas.get(name, [])
        return len(records) == len(src[name].words) and all(
            item[0] == f'{name}.w{j}' for j, item in enumerate(records, 1))

    def complete(name):
        return all(src[name].words) and all(a[field] for a in atlas[name])

    def equal(name):
        return all(w == a[field] for w, a in zip(src[name].words, atlas[name]))

    def boxed(name):
        return all(a[2] for a in atlas[name])

    with (folder / 'positions.tsv').open() as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    line = np.array([r['id'].rsplit('.', 1)[0] for r in rows])
    places = np.array([r['id'] for r in rows])
    q = np.array([r['q'] for r in rows])
    inp = np.load(folder / 'input.npz')
    y = inp['y'].astype(int)
    active = inp['sp'][:, 0, :].any(1)
    words = {a[0]: a for name in src for a in atlas.get(name, [])}
    mismatches = [i for i in np.flatnonzero(active)
                  if rows[i]['word'] != words[places[i]][field]]
    empty = sum(not words[places[i]][field] for i in mismatches)
    emit(f'\n{edition}. В исходных данных {len(src)} строк P0, из них {len(set(line))} с заданиями.')
    emit(f'Ненулевая тройка над целью в {active.sum()} заданиях. Поле самой цели отличается '
         f'либо отсутствует в {len(mismatches)}, из них пустое поле у {empty}.')
    emit('Последовательный отбор. Каждая строка таблицы сообщает только новые исключения.')
    emit('Правило\tУшло строк\tМест\tЗаданий\tОсталось строк\tМест\tЗаданий')
    keep = np.ones(len(rows), dtype=bool)

    def cut(label, test):
        before = keep.copy()
        passed = {k for k in set(line[before]) if test(k)}
        keep[:] &= np.isin(line, list(passed))
        def counts(m):
            return len(set(line[m])), len(set(places[m])), int(m.sum())
        emit(label, *counts(before & ~keep), *counts(keep), sep='\t')

    cut('До ограничений', lambda k: True)
    cut('Нет предыдущей соседней P0', lambda k: previous[k] is not None)
    for title, rule in [('Число слов или индексы', indexed), ('Неполное чтение', complete),
                        ('Текст различается', equal), ('Нет рамки', boxed)]:
        cut(title+' в текущей', rule)
        cut(title+' в предыдущей', lambda k: rule(previous[k]))

    models = ['base', 'S', 'SPAM', 'SPAM_page']
    if edition == 'ZL':
        models.append('Sshift')
    emit('Строгая подвыборка. Положительная разность означает уменьшение потерь относительно base.')
    emit('Задача\tМодель\tn\tБит\tТочность %\tРазность бит\tТетрадей с выигрышем/всего\tp')
    for label, valid in [('kt', y < 2), ('prefix', y >= 2)]:
        sel = keep & valid
        for model in models:
            v = np.load(folder / (model+'.npz'))['v'][:, :, :6]
            pred = v[:, sel].astype(float).mean(0)
            loss = -np.log2(np.maximum(1e-10, pred[np.arange(sel.sum()), y[sel]]))
            if model == 'base':
                base = loss
            delta = base - loss
            clusters = np.array([delta[q[sel] == key].sum() for key in np.unique(q[sel])])
            sims = np.zeros(1)
            for x in clusters:
                sims = np.r_[sims+x, sims-x]
            p = (np.abs(sims) >= abs(delta.sum())-1e-10).mean()
            emit(label, model, sel.sum(), f'{loss.mean():.6f}',
                 f'{100*(pred.argmax(1)==y[sel]).mean():.3f}', f'{delta.mean():.6f}',
                 f'{(clusters>0).sum()}/{len(clusters)}' if model != 'base' else '—',
                 f'{p:.6f}' if model != 'base' else '—', sep='\t')


if __name__ == '__main__':
    atlas = lookup()
    with (HERE / 'alignment.txt').open('w') as stream:
        def emit(*values, **kw):
            print(*values, **kw, file=stream)
        emit('Проверка после просмотра основных результатов. Основной набор не менялся.')
        emit('Сравниваем с Explorer все слова текущей и предыдущей непрерывной строки P0.')
        emit('Требуем те же порядковые идентификаторы, полное совпадающее чтение и наличие всех рамок.')
        emit('В начале считаются только строки, где было задание. Место — уникальный номер слова.')
        emit('Задание — место плюс тип маски. Одна позиция может участвовать в двух заданиях.')
        emit('Ненулевой тройкой называем хотя бы один пригодный ответ в окне над целью.')
        emit('Пример расхождения f34r.4.w7. Разбор даёт oltchedy, в Explorer там otedy. '
             'Предшествующие chckhy и oltchedy в карте объединены в одно слово.')
        emit('Фильтр использует полные чтения, включая сам ответ. Это может отобрать более лёгкие случаи.')
        emit('Результаты условны. Совпадение транскрипций не удостоверяет точность рамки на фото.')
        emit('Проверяются сохранённые прогнозы на оставшихся местах. Обучение и его ошибки не исправлялись.')
        emit('Приведён двусторонний перебор знаков сумм по тетрадям без поправки на поиск.')
        for book in ('ZL', 'IT'):
            report(book, atlas, emit)
