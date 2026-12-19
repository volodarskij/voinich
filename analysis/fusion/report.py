from experiment import *
def local(name):return read('fusion/'+name+'.tsv')
scores=local('scores');codes=local('codes')
html="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Войнич · Текст и рисунок</title>
<style>body{max-width:970px;margin:4vw auto;padding:0 3vw;background:#f8f6f0;color:#163639;font:17px/1.5 system-ui}h1,h2{font-family:Georgia;font-weight:400}h1{font-size:38px}h2{font-size:26px;margin-top:32px}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{border-bottom:1px solid #d5dad4;text-align:right;padding:8px}td:first-child,th:first-child{text-align:left}section{overflow:auto;background:white;border-radius:12px;padding:12px}summary{cursor:pointer;padding:7px}b{color:#b14426}small{color:#536467}details{margin:6px 0;background:white}code{color:#8f361f}</style>
<h1>Войнич · Текст и рисунок</h1>
<p>Прогноз по уже прочитанному тексту оказался точнее прогноза с добавлением всех четырёх групп визуальных признаков. Разница составила 14 ответов в каждом чтении. Интервалы допускают и небольшой выигрыш.</p>
<h2>Присутствие q или d</h2>
<p>Точность в процентах и изменение логарифмической потери в битах на выбор. Положительный выигрыш означает улучшение. У всех строк таблицы одинаковая память в пределах страницы.</p>
<section><table><tr><th>Дополнение к тексту</th><th>ZL · %</th><th>Выигрыш ZL</th><th>IT · %</th><th>Выигрыш IT</th></tr>"""
for key,title in [('text','Без дополнений'),('color','Цвет'),('counts','Объём разметки'),('objects','Объекты'),('grid','Сетка 8 × 8'),('all','Все четыре группы'),('rbf','Нелинейная модель'),('meta','Почерк и раздел'),('combined','Изображение, почерк и раздел')]:
    html+='<tr><td>'+title+'</td>'
    for b in ('ZL','IT'):
        r=next(t for t in scores if t['book']==b and t['model']==key+'_memory' and t['kind']=='QD' and t['ref']=='text_memory')
        html+=f"""<td>{100*float(r['accuracy']):.2f}</td><td>{float(r['gain']):+.5f}</td>""".replace('.',',')
    html+='</tr>'
html+='''</table></section>
<h2>Две залитые звезды подряд на f115r</h2><p>Пятая стоит у строки 13, шестая — между 18 и 19. В строке 18 всего один выбор, и модель ошиблась на нём. В строке 19 она верно предсказала четыре выбора из пяти. Оба промежутка по средней потере близки к середине выборки. По этому эпизоду судить о смене ключа нельзя.</p>
<h2>Проверка 367 строк</h2><p>● — закрашенная звезда, ○ — светлая, прочерк — нет звезды. В столбце PF первый бит означает начальный p или f, второй — присутствие p или f в словах после первого. Сопоставьте положение по ручной разметке и по высоте. Ручная привязка учитывала вид текста.</p>'''
for b in ('ZL','IT'):
    for i in range(112,116):
        for side in 'rv':
            page='f'+str(i)+side
            data=[{r['address']:r for r in codes if r['book']==b and r['map']==m and r['address'].startswith(page+'.')} for m in ['row','nearest']]
            def mark(r):return {'-':'—','1':'●','0':'○'}[r['fill']]
            html+='<details '+('open' if b=='ZL' and page=='f115r' else '')+'><summary>'+b+' · '+page+'　'+''.join(mark(r) for r in data[0].values() if r['star']=='1')+'</summary><section><table><tr><th>Строка</th><th>Вручную</th><th>Высота</th><th>PF</th><th>HEX</th><th>Текст EVA</th></tr>'
            for addr,r in data[0].items():
                tag=' style="background:#ffe5ca"' if addr in ['f115r.13','f115r.18','f115r.19'] else ''
                html+=f"""<tr{tag}><td>{addr}</td><td>{mark(r)}</td><td>{mark(data[1][addr])}</td><td>{r['pf2']}</td><td><code>{r['hex']}</code></td><td>{r['text']}</td></tr>"""
            html+='</table></section></details>'
(D/'report.html').write_text(html+'</html>')
