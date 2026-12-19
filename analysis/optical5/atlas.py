from scan import *
import base64,csv
from collections import Counter
data=np.load(P/'optical.npz');R=data['R'];labels=data['atlas24'];dist=data['distance']
html="""<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Атлас 113–114</title><style>
body{background:#f8f4e9;color:#293f40;max-width:1080px;margin:3vw auto;padding:0 3vw;font:17px/1.5 system-ui}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}article{padding:14px;background:white;border-radius:8px}section{display:flex;flex-wrap:wrap;gap:4px}button{border:none;cursor:pointer;height:60px;padding:0}button:hover{outline:2px solid teal}small{color:#60746f}dialog{border:none;background:#f8f4e9;max-width:94vw}#zoom{width:min(520px,85vw);height:260px;position:relative}i{position:absolute;top:93px;height:60px;outline:2px solid #19ebdb}h1{line-height:1.1}strong{font-size:21px}
"""
for p in pages:
 raw=(P.parent/'stage38/cache'/(p+'.jpg')).read_bytes()
 html+='.'+p+'{background-image:url(data:image/jpeg;base64,'+base64.b64encode(raw).decode()+')}'
html+='''</style><h1>Атлас форм · 113 и 114</h1><p>{len(R)} фрагментов чернил · 24 класса. В каждой группе показаны 12 примеров, ближайших к её центру. Нажмите на фрагмент, чтобы увидеть его в строке. Номер обозначает группу похожих форм. Один фрагмент может включать часть знака или связку.</p><p>Для иллюстрации центры рассчитаны по всем четырём сторонам. При проверке предсказаний они обучались заново без проверяемой стороны.</p><main>'''
for k in range(24):
 ids=np.where(labels==k)[0];idx=ids[np.argsort(dist[ids])[:12]]
 html+=f'<article><strong>Ф{k+1:02}</strong>　{len(ids)} примеров<section>'
 for j in idx:
  p,start,y,x,w=R[j];y,x,w=map(int,(y,x,w))
  f=data['F'][j].astype(int)
  axis=['—','↘','│','↙'][f[5:9].argmax()] if sum(f[5:9]) else '?'
  desc=f'№ {j} · петли {f[0]} · точки ветвления {f[2]} · ось {axis} · над линией {f[10]} px · возможная связка {int(f[15])}'
  html+=f"""<button title="{p} · {x}, {y}" class="{p}" style="width:{w}px;background-position:-{x}px -{y-37}px" onclick="showBox('{p}',{x},{y},{w},'{desc}')"></button>"""
 html+='</section><small>'+' · '.join(p+' '+str(sum(R[ids,0]==p)) for p in pages)+'</small></article>'
html=html.replace('{len(R)}',str(len(R)))
html+='''</main><dialog onclick="this.close()"><div id=zoom><i></i></div><p></p>Ось показана без направления движения пера. Нажмите для закрытия</dialog><script>
function showBox(p,x,y,w,desc){const d=document.querySelector('dialog'),z=d.querySelector('div');d.showModal();let a=Math.round((z.clientWidth-w)/2);z.className=p;z.style.backgroundPosition=(a-x)+'px '+(130-y)+'px';let m=z.querySelector('i');m.style.left=a+'px';m.style.width=w+'px';d.querySelector('p').textContent=p+' · x = '+x+' · y = '+y+' · ширина '+w+' px · '+desc}
</script></html>'''
(P/'atlas.html').write_text(html)
