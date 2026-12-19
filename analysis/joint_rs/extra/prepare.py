"""Generate historical comparison texts. Requires Python 3 and curl for missing sources."""
import csv, hashlib, html, json, re, runpy, subprocess, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / 'raw'
RAW.mkdir(exist_ok=True)
manifest = ['file\tsha256\trevision\turl']
books = []
expected = {}
if (HERE / 'sources.tsv').is_file():
    with (HERE / 'sources.tsv').open(encoding='utf-8') as f:
        expected = {r['file']:r['sha256'] for r in csv.DictReader(f, delimiter='\t')}

def fetch(file, url):
    p = RAW / file
    if not p.exists():
        body = subprocess.check_output(['curl','-fsSL','--max-time','45',url])
        p.write_bytes(body)
    raw = p.read_bytes()
    if file in expected and hashlib.sha256(raw).hexdigest()!=expected[file]:
        raise ValueError(f'Raw source changed: {file}. Check the saved edition and the extraction rules.')
    if file.endswith('.xlsx'):
        manifest.append('\t'.join([file, hashlib.sha256(raw).hexdigest(), '-', url]))
        return
    s = raw.decode('utf-8-sig').replace('\r\n','\n')
    rev = re.search(r'"wgRevisionId":(\d+)', s)
    manifest.append('\t'.join([file, hashlib.sha256(raw).hexdigest(), rev[1] if rev else '-', url]))
    return s

def pg(num, start, end):
    source = fetch(f'{num}.txt', f'https://www.gutenberg.org/cache/epub/{num}/pg{num}.txt')
    return '\n'.join(source.split('\n')[start-1:end])

def clean(s):
    s = unicodedata.normalize('NFC', s)
    s = re.sub(r'\[\d+\]', '', s)
    s = re.sub(r'[º\u0370-\u03ff\u1f00-\u1fff\u0300-\u036f]+', '#', s)
    s = re.sub(r'\[(?:Illustration[^\]]*|un croix)\]', '#', s)
    s = re.sub(r'\.{3,}|\*\s*\*\s*\*|&|\d+', '#', s)
    return ' '.join(re.findall(r'[^\W\d_]+|#', s))

def add(id, lang, title, source, runs):
    url = f'https://www.gutenberg.org/ebooks/{source}' if type(source)==int else source
    text = ' # '.join(filter(None, (clean(run) for run in runs)))
    text = re.sub(r'#(?: #)+', '#', text).strip('# ')
    assert re.fullmatch('[a-z0-9_]+',id) and len(text)>5000 and id not in {b['id'] for b in books}
    assert not re.search(r'\b(gutenberg|recensere|wikisource|illustration)\b',text,re.I)
    books.append(dict(id=id,lang=lang,title=title,url=url,text=text))
    print(id, sum(map(str.isalpha,text)), len(text.split())-text.count('#'),text.count('#'))

def blocks(s):
    return [p.strip() for p in re.split(r'\n[ \t]*\n+', s) if p.strip()]

it = pg(33954,1156,2783)
assert it.startswith('AL NOME DI DIO') and it.endswith('sirà agresto.')
add('cocina','italian','Il libro della cucina del sec. XIV',33954,blocks(it))
fr = pg(44070,11171,16886)
assert fr.startswith('_Primo_') and fr.endswith('teste et queue.')
add('menagier','french','Le Ménagier de Paris, II, articles 2–5',44070,blocks(fr))
en = pg(8102,1313,3810)
assert en.startswith('FOR TO MAKE GRONDEN') and en.endswith('a pye.')
add('cury','english','The Forme of Cury',8102,
    [p for p in blocks(en) if not p.startswith(('[','N.B.')) and not p.isupper()])
cha = pg(45027,9836,11240)
assert cha.strip().startswith('Litell Lowis') and cha.endswith('y-now].')
cha = re.sub(r' {3,}[0-9]+$', '', cha, flags=re.M)
add('astrolabe','english','Geoffrey Chaucer, A Treatise on the Astrolabe, prologue and parts I–II',45027,
    [p for p in blocks(cha) if not p.isupper()])

LA = 'https://la.wikisource.org/wiki/'
def latin(name):
    return fetch(name.replace('/', '_')+'.html', LA+name)
def untag(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s))
def poem(name):
    s = latin(name).split('<div class="poem">')[1].split('</div>')[0]
    s = re.sub(r'<span class="plainlinks".*?</span>', '', s, flags=re.S)
    s = re.sub(r'<br\s*/?>', ' ', s)
    assert len(s)>25000
    return untag(s)
add('manilius','latin','Marcus Manilius, Astronomica I–V',LA+'Astronomica',
    [poem('Astronomica/'+n) for n in ('I','II','III','IV','V')])

sidrach = fetch('44549.html','https://www.gutenberg.org/cache/epub/44549/pg44549-images.html')
# The printed chapter numbering skips CCCLXXXII.
chapters = re.split(r'<h3 id="cap-\d+">.*?</h3>',sidrach.split('<h2 id="indice">')[0], flags=re.S)[1:]
assert len(chapters)==556
def sidrach_text():
    for chapter in chapters:
        for p in re.findall(r'<p(?: class="subtitle")?>(.*?)</p>', chapter, re.S):
            assert 'class="label"' not in p
            yield untag(re.sub(r'<a class="fnanchor [^"]*".*?</a>', '', p, flags=re.S))
add('sidrach','italian','Il libro di Sidrach, XIV sec., ed. Adolfo Bartoli (1868), I–DLVII, selections',44549,sidrach_text())

def content(name):
    return latin(name).split('id="mw-content-text"')[1].split('<!--')[0]

def paras(s):
    return re.findall(r'<p>(.*?)</p>', s, re.S)

def apicius():
    for num in ('I','II','III','IV','V','VI','VII','VIII','IX','X'):
        for p in paras(content('De_re_coquinaria/Liber_'+num)):
            text = re.sub('[ìîñ]', '#', untag(p)).strip()
            if text and not text.isupper():
                yield text
add('apicius','latin','Apicius, De re coquinaria I–X, selections',LA+'De_re_coquinaria',apicius())

for name in ['Isidorus','Beda']:
    ref = f'De_natura_rerum_%28{name}%29'
    def nature():
        for p in paras('<p>CAPUT PRIMUM.'+content(ref).split('CAPUT PRIMUM.',1)[1]):
            s = re.sub(r'\(\d{4}[A-D]\)', '', untag(p))
            s = re.sub(r'CAPUT [IVXLC]+\.?[^\n]*', '#', s)
            if len(s.strip())>10:
                yield s
    add(name.lower()+'_natura','latin',name+', De natura rerum, selections',LA+ref,nature())

def hortulus():
    for p in re.findall(r'<div class="poem">(.*?)</div>', content('Hortulus'), re.S):
        yield re.sub(r'114\.\d+[A-D]?\|', '', untag(p))
add('hortulus','latin','Walafridus Strabo, Hortulus',LA+'Hortulus',hortulus())

def sphere():
    for ch in ['primum','secundum','tertium','quartum']:
        s = content('De_Sphaera_Mundi/Capitulum_'+ch).split('prp-pages-output')[1]
        for p in paras(s):
            # Leave out the italic commentary, marginal variants and Greek words.
            p = re.sub(r'<span [^>]+margin-(?:right|left):-7em[^>]*>.*?</span>', '#',p,flags=re.S)
            p = re.sub(r'<i>.*?</i>', '#',p,flags=re.S)
            p = re.sub(r'<span class="dropinitial"[^>]*>\s*([A-Z])\s*</span>',r'\1',p)
            p = untag(p)
            if len(p.strip())>50 and 'inline' not in p:
                yield p
add('sphaera','latin','Ioannes de Sacrobosco, Sphaera I–IV, Venice 1586, selections',
    LA+'De_Sphaera_Mundi',sphere())

# Use the same XLSX reader and the same treatment of word variants as the older sample.
dataset = HERE.parents[1]/'stage31/german/extract.py'
ridges = runpy.run_path(str(dataset))
ridges['read'].__globals__['ROOT'] = HERE
RIDGES = 'https://www.linguistik.hu-berlin.de/de/institut/professuren/korpuslinguistik/forschung/ridges-projekt/'
def xlsx(ids):
    for id in ids:
        file = id+'.xlsx'
        fetch(file, RIDGES+'download-files/v9/'+file)
        rows, spans = ridges['read'](id)
        words = ridges['tokens'](rows,spans)
        assert len(words)>900
        yield ' '.join(('# ' if 'head' in rows[i] else '') + w.replace('[…]', '#').replace('¶', '#').replace('ə','#')
                       for i,w in words.items())
add('tallat','german','Johannes Tallat, Artzney Buchlein der Kreutter, Leipzig 1532, selections',
    RIDGES+'download/download-version-9.0',xlsx(['artzneybuchleinderkreutter'+s+'-1532-tallat'
                                                  for s in ('-abrotanum','','-cretanus')]))
add('brunfels','german','Otto Brunfels, Contrafayt Kreüterbuch, Straßburg 1532, selections',
    RIDGES+'download/download-version-9.0',xlsx(['contrafaytkreuterbuch-'+s
           for s in ('ccxxxvii','cclvii-cclxx-1532-brunfels','cclxxi-ccxc-1532-brunfels','1532-brunfels')]))

assert sum(sum(map(str.isalpha,b['text'])) for b in books) <= 5000000
assert len(books)==13
summary = ['id\tlang\tletters\twords\tbreaks\tsha256_utf8_text']
for b in books:
    s=b['text']
    assert all(w == '#' or w.isalpha() for w in s.split())
    summary.append('\t'.join(map(str, (b['id'],b['lang'],sum(map(str.isalpha,s)), len(s.split()) - s.count('#'),s.count('#'),hashlib.sha256(s.encode()).hexdigest()))))
(HERE/'stats.tsv').write_text('\n'.join(summary)+'\n')
(HERE/'sources.tsv').write_text('\n'.join(manifest)+'\n')
tmp=HERE/'books.new'
tmp.write_text(''.join(json.dumps(b,ensure_ascii=False)+'\n' for b in books),encoding='utf-8')
tmp.replace(HERE/'books.jsonl')
