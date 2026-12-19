from pathlib import Path
import csv,html
D=Path(__file__).resolve().parent
def read(n):
    with (D/(n+'.tsv')).open() as f:return list(csv.DictReader(f,delimiter='\t'))
rows=read('lines')
page="""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Войнич · f113v и f114r</title>
<style>body{max-width:1180px;margin:3vw auto;padding:0 3vw;background:#f7f4ec;color:#153637;font:16px/1.55 system-ui}h1,h2{font-family:Georgia;font-weight:400}section{display:flex;flex-wrap:wrap;gap:12px}article{background:white;border-radius:12px;padding:14px;flex:1;min-width:260px}summary{cursor:pointer;padding:7px}b{color:#a44925}i{display:inline-block;width:11px;height:12px;border-radius:2px;margin-right:2px;background:#d3d9d4}i.y{background:#007c72}i.d{background:#b54123}small{color:#4a6364}a{color:#186c66}table{border-collapse:collapse;width:100%}td,th{padding:5px;border-bottom:1px solid #e4e6df;text-align:left}tr.mark{background:#fbe2c7}tr.start{border-top:2px solid #788d8d}td:last-child{font:14px/1.5 monospace}details{background:white;margin:10px 0;padding:10px;border-radius:8px;overflow:auto}</style>
<h1>Войнич · f113v и f114r</h1>
<p>Одна клетка — один выбор между a… и da… после читаемого слова. <i class="d"></i> есть d, <i></i> нет d. В столбце Q зелёным отмечено q. Слева от адреса ● и ○ обозначают звёзды с закрашенным и светлым центром по ручной привязке.</p>"""
def stripe(t,k='d'):return ''.join('<i class="'+(k if b=='1' else '')+'"></i>' for b in t)
for b in ['ZL','IT']:
    page+='<h2>'+b+'</h2><section>'
    for p,l,h in [('f113v',1,49),('f114r',1,22),('f114r',23,45)]:
        t=''.join(r['D'] for r in rows if r['book']==b and r['page']==p and l<=int(r['line'])<=h)
        page+=f'<article>{p} · {l}–{h}<h2>{t.count("1")} из {len(t)} · {100*t.count("1")/len(t):.1f}%</h2>'+stripe(t)+'</article>'
    page+='</section>'
    for p in ['f114r','f113v']:
        page+='<details '+('open' if p=='f114r' and b=='ZL' else '')+'><summary>'+p+' · '+b+' · раскрыть строки</summary><table><tr><th>№</th><th>D</th><th>Q</th><th>Текст EVA</th></tr>'
        for r in rows:
            if (r['book'],r['page'])!=(b,p):continue
            tag='mark' if p=='f114r' and int(r['line']) in (22,23) else 'start' if r['linked']=='0' else ''
            page+='<tr class="'+tag+'"><td>'+{'1':'●','0':'○','-':''}[r['fill']]+r['line']+'</td><td>'+stripe(r['D'])+'</td><td>'+stripe(r['Q'],'y')+'</td><td>'+html.escape(r['text'])+'</td></tr>'
        page+='</table></details>'
page+='<small>Включены P0/P1. На f114r адрес 34 относится к Pr и исключён. Толстая черта — разрыв связности по транскрипции. Пробелы показаны упрощённо. Символ ? обозначает неясное чтение. Наличие начального d в тексте само по себе не означает пригодность позиции для сравнения.</small>'
(D/'report.html').write_text(page)
