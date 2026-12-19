"""Generate a local index. The indicators sit outside the untouched line images."""
import csv
from pathlib import Path
from collections import defaultdict

D = Path(__file__).resolve().parent
def table(name):
    with (D/name).open() as f:
        return list(csv.DictReader(f, delimiter='\t'))

groups = defaultdict(list)
for row, coord in zip(table('gaps.tsv'), table('map.tsv')):
    assert row['id']==coord['id']
    groups[coord['file']].append((row,coord))
html = ['''<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Просвет после ol · Beinecke MS 408</title>
<style>
body{margin:2rem auto;padding:0 2vw;max-width:1450px;background:#faf8f3;color:#25211c;font:17px/1.5 system-ui}
a{color:#264c64}h1{font:2rem Georgia,serif}figure{padding-top:.6rem;margin:1.75rem 0;border-top:1px solid #d5c9b9}
figcaption{display:flex;flex-wrap:wrap;gap:.45rem 1.4rem}b{color:#165656}b.target{color:#a03916}
img{display:block;width:100%}aside{height:1.55rem;position:relative}
aside b{position:absolute;transform:translateX(-50%);white-space:nowrap;font-size:15px}
</style><h1>Просвет после <i>ol</i></h1>
<p>Стрелка над снимком указывает середину стыка по карте. Номер после w в подписи означает позицию в строке ZL.
<b class="target">Красным выделены цели</b>, <b>зелёным — контроли</b>. В подписях приведены измерение в основной полосе и разброс девяти настроек. Нажмите на фото, чтобы открыть его в исходном размере.</p>
<p><a href="README.md">Выводы и методика</a> · <a href="gaps.tsv">Таблица</a> ·
<a href="https://collections.library.yale.edu/catalog/2002046">Beinecke Rare Book and Manuscript Library, Yale University, MS 408</a></p>''']
for file, group in sorted(groups.items(), key=lambda pair:all(r['role']!='target' for r,_ in pair[1])):
    labels, marks = [], []
    line = Path(file).stem
    for r,coord in group:
        css = r['role']
        status = {'above':'помеха сверху','below':'помеха снизу','unstable':'неустойчиво','ok':''}[r['review']]
        px = f"{r['px']} [{r['min_px']}–{r['max_px']}] пкс"
        if status:
            px = status if status.startswith('помеха') else px + ', ' + status
        labels.append(f'<span><b class="{css}">{r["id"]} · {r["ZL"]}</b> {px}</span>')
        x = 100*float(r['local_x'])/int(coord['region'].split(',')[2])
        marks.append(f'<b class="{css}" style="left:{x:.3f}%">↓</b>')
    html.append(f'<figure id="{line}"><figcaption>{"".join(labels)}<a href="{coord["url"]}">Yale IIIF</a></figcaption>'
                f'<aside>{"".join(marks)}</aside><a href="{file}"><img src="{file}" alt="{line}"></a></figure>')
(D/'index.html').write_text('\n'.join(html)+'\n</html>\n')
