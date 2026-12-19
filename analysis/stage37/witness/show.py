"""Generate a local, script-free reader for the four photographed positions."""
from html import escape
from corpus import HERE, read
from audit import CASES

TEXT=[
("Постные пирожки","Czu", "Zu",
"На берлинском листе красное заглавие начинается после двух чёрных слов. В Вене ему отведена отдельная строка. Разница в одной букве совместима с обычной вариативностью написания."),
("Сыр и молоко","Item", "It(em)",
"В Базеле полное слово начинает строку перед nym. В Гейдельберге найдите nym в последней строке. Перед ним стоит сокращение, которое редакторы раскрывают как Item."),
("Перепела","NIm","[N]Im",
"В Берлине слева стоит крупная красная N. В Вене на её месте отступ. Квадратные скобки обозначают восстановление редакторов. Оба слова открывают строку."),
("Где начинается строка","NIm","[N]Im",
"Электронное издание ставит берлинское NIm после трёх слов заглавия. На листе заглавие правее, а NIm стоит у левого края. Предполагаемый сдвиг начала строки не подтвердился.")
]
def make():
    page=['''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Закрытое слово в двух рукописях</title>
<style>
*{box-sizing:border-box}body{max-width:1060px;margin:3rem auto;padding:0 4%;font:17px/1.5 system-ui;color:#292521;background:#fcfaf6}
h1,h2,.words{font-family:Georgia,serif;font-weight:normal;line-height:1.2}
h1{font-size:clamp(34px,5vw,56px);margin:.4em 0}h2{font-size:30px;margin:.2em 0 .7em}
p{max-width:78ch}.source,footer{font-size:14px;color:#62584f}article,footer{border-top:1px solid #d5ccbd;margin-top:2em;padding-top:1.5em}
a,summary,b{color:#8f2d1f}summary{cursor:pointer;font-weight:600;margin:1.2em 0}
.words{font-size:clamp(20px,3vw,26px);display:grid;grid-template-columns:58px 1fr;gap:8px;margin:.5em 0}
img{display:block;width:100%;margin:.5em 0 1.4em}img.small{max-width:630px}
</style><main><div class="source">CoReMA · четыре пары фрагментов</div>
<h1>Закрытое слово в двух рукописях</h1>
<p>Во всех четырёх случаях сходство установлено по дальней части рецепта. Здесь видны только шесть слов справа от скрытой позиции. Черта ∣ отмечает начало строки в транскрипции. Раскройте чтения и проверьте их на листах. Нажатие на снимок открывает фрагмент крупнее.</p>''']
    forms=list(read(HERE/'blind.tsv'))
    plates=list(read(HERE/'images.tsv'))
    for idx,((a,b,kind,i,j),(title,x,y,comment)) in enumerate(zip(CASES,TEXT)):
        row=next(r for r in forms if (r['a'],r['b'],r['test'],int(r['i']),int(r['j']))==(a,b,kind,i,j))
        page.append(f'<article><div class="source">{a} · {b} · совпало {row["score"]} из 6 соседей</div><h2>{title}</h2>')
        for side in ('a','b'):
            key=row[side].split('.')[0].capitalize()
            phrase=escape(row['context_'+side].replace('|','∣'))
            page.append(f'<div class="words"><b>{key}</b><span>{phrase}</span></div>')
        page.append(f'<details><summary>Открыть слова и снимки</summary><p>{comment}</p>')
        for plate,target in zip(plates[2*idx:2*idx+2],(x,y)):
            caption=escape(f"{plate['holding']}, {plate['folio']}, {plate['lines']}")
            f=plate['file']
            page.append(f'<b>{target}</b> · <a class="source" href="{plate["leaf"]}">{caption}</a><a href="{f}"><img class="{"small" if f.endswith("301r.jpg") else ""}" src="{f}" alt="{caption}"></a>')
        page.append('</details></article>')
    page.append('''</main><footer>Транскрипции A. Böhm и H. W. Klug, CoReMA (2021), CC BY 4.0. Фрагменты факсимиле CoReMA/GAMS, Universität Graz, <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">CC BY-NC-SA 4.0</a>. <a href="images.tsv">IIIF и шифры</a> · <a href="README.md">Методика и контроль</a></footer></html>''')
    (HERE/'compare.html').write_text('\n'.join(page),encoding="utf-8")
if __name__=="__main__":make()
