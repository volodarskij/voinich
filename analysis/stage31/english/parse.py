"""Public-domain 1850 edition at Project Gutenberg. Extract plate text and article bodies separately."""
from pathlib import Path
import re,html,json,hashlib,subprocess
D=Path(__file__).resolve().parent
src='https://www.gutenberg.org/cache/epub/49513/pg49513-images.html'
def plain(s):
 s=re.sub('<span class="pagenum".*?</span>',' ',s,flags=re.S)
 return ' '.join(html.unescape(re.sub('<.*?>','',s,flags=re.S)).split())
def sections(d):
 start=d.index('<h3>\nAMARA');e=d[start:d.index('<h2>DIRECTIONS FOR MAKING SYRUPS')]
 h=list(re.finditer('<h3>(.*?)</h3>',e,re.S))
 for j,m in enumerate(h):
  header=plain(m[1]).strip('. ')
  text=e[m.end():h[j+1].start() if j+1<len(h) else len(e)]
  pars=[plain(s) for s in re.findall(r'<p(?: [^>]*)?>(.*?)</p>',text,re.S) if plain(s)]
  yield dict(id=str(j+1),label=header,text=' '.join(pars),paras=pars)
def plates(d):
 part=d.split('<h2>CULPEPER')[0]
 for pid,s in re.findall(r'id="Plate_(\d+)".*?<table.*?>(.*?)</table>',part,re.S):
  cells=[plain(z) for z in re.findall(r'<td [^>]+>(.*?)</td>',s,re.S) if 'THOMAS KELLY' not in z]
  for i,t in enumerate(cells,1):yield dict(id=f'P{int(pid):02}.{i}',label=t)
def main():
 f=D/'full.html'
 if not f.exists():subprocess.run(['curl','-fsSL','--retry','3',src,'-o',str(f)],check=True)
 print(src,hashlib.sha256(f.read_bytes()).hexdigest())
 d=f.read_text()
 for coll,fn in [(list(sections(d)),'articles'),(list(plates(d)),'plates')]:
  (D/(fn+'.json')).write_text(json.dumps(coll,ensure_ascii=False,indent=1)+'\n')
  print(fn,len(coll))
if __name__=='__main__':main()
