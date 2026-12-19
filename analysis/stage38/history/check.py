"""Проверка локальных сканов и измерение цвета в выбранных вручную точках."""
from pathlib import Path
import colorsys
import csv
import hashlib
import statistics
import sys
import urllib.request

from PIL import Image

BASE = Path(__file__).resolve().parent


def color(im, x, y):
    rgb = tuple(statistics.median(channel) for channel in zip(*(
        im.getpixel((i, j)) for i in range(x - 9, x + 10) for j in range(y - 9, y + 10)
    )))
    h = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))[0] * 360
    print(f'{x},{y}\t{rgb}\t{h:.1f}°')


def check(fetch):
    groups = {}
    with (BASE / 'scans.tsv').open(encoding='utf-8') as fp:
        for row in csv.DictReader(fp, delimiter='\t'):
            path = BASE / row['file']
            if fetch and not path.exists():
                with urllib.request.urlopen(row['url'], timeout=45) as source:
                    data = source.read()
                if hashlib.sha256(data).hexdigest() != row['sha256']:
                    raise ValueError(f'Ответ сервера отличается от исходного скана {path}')
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(data)
            if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
                raise ValueError(path)
            centers = [tuple(map(int, pt.split(','))) for pt in row['centers_xy'].split()]
            count = row['head_count']
            if count != 'NA' and len(centers) != int(count):
                raise ValueError(f'Число точек расходится с разметкой {path}')
            groups.setdefault(row['year'], {})[int(row['chapter'])] = count
            with Image.open(path) as im:
                if im.size != (int(row['width']), int(row['height'])):
                    raise ValueError(path)
                if row['file'] == '1484/299.jpg':
                    print('Tormentilla, слева направо, затем корень. Центр, медианы RGB, тон HSV')
                    for x, y in centers + [(561, 879)]:
                        color(im, x, y)
    for year, chapters in groups.items():
        print(year, 'гл. 35, 142, 145', [chapters[ch] for ch in (35, 142, 145)])
    if set(groups) != {'1484', '1486'} or any(len(ch) != 7 for ch in groups.values()):
        raise ValueError('Ожидалось по семь изображений каждого издания')


if __name__ == '__main__':
    check('--fetch' in sys.argv)
