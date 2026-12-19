# -*- coding: utf-8 -*-
"""
Парсер IVTFF (ZL3b-n.txt) -> чистый корпус слов EVA с метаданными.

IVTFF формат:
  <f1r.1,@P0>   <%>fachys.ykal.ar.ataiin...<!@254;>
  - <locus> = <folio.line,transcode>
  - '.' и ',' = разделители слов (пробелы)
  - '<...>' = inline markers/comments, снять
  - '<!...>' и '<!...!>' = комментарии
  - '[a:b]' = альтернативное чтение (берём первый вариант a)
  - '{...}' = редакторские вставки, снять
  - '@NNN;' = спец-символы вне алфавита
  - '%' , '*' , '?' = нечитаемое
Язык Currier: из строки <fXXX> ... $L=A/B (H=hand). Мы берём $L (Currier language).
"""
import re, json, sys, collections

SRC = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ZL3b-n.txt"
OUT = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

locus_re = re.compile(r'^<(f[0-9]+[rv][0-9]?)\.(\d+)([,;][^>]*)?>')
folio_hdr_re = re.compile(r'^<(f[0-9]+[rv][0-9]?)>\s*(.*)')
var_re = re.compile(r'\$([A-Z])=([A-Za-z0-9])')

def strip_inline(s):
    # убрать <...> маркеры (включая <! ... > и <% > и <$>)
    s = re.sub(r'<[^>]*>', '', s)
    # альтернативные чтения [a:b] -> a ; [a:b:c] -> a
    s = re.sub(r'\[([^\]:]*)(?::[^\]]*)?\]', r'\1', s)
    # редакторские {...} -> убрать содержимое-комментарий, но {  } часто = вставка; убираем целиком
    s = re.sub(r'\{[^}]*\}', '', s)
    # спецсимволы @NNN; -> заменяем на маркер '?' (нечит. глиф)
    s = re.sub(r'@\d+;', '?', s)
    return s

def parse():
    folios = {}   # folio -> {lang, hand}
    cur_folio = None
    cur_lang = None
    lines = []    # list of dict
    with open(SRC, encoding='utf-8') as f:
        for raw in f:
            line = raw.rstrip('\n')
            if not line.strip():
                continue
            # заголовок фолио с переменными
            m = folio_hdr_re.match(line)
            if m:
                cur_folio = m.group(1)
                rest = m.group(2)
                vars = dict(var_re.findall(rest))
                cur_lang = vars.get('L')  # Currier language A/B
                folios[cur_folio] = {'lang': cur_lang, 'hand': vars.get('H')}
                continue
            if line.startswith('#'):
                continue
            m = locus_re.match(line)
            if not m:
                continue
            folio = m.group(1)
            lineno = int(m.group(2))
            lang = folios.get(folio, {}).get('lang')
            # текст после locus
            text = line[m.end():]
            text = strip_inline(text)
            # разделители слов: . , (в IVTFF пробел внутри locus не бывает как разделитель слова)
            # оставшиеся пробелы тоже трактуем как границы
            text = text.replace(',', '.')
            raw_words = re.split(r'[.\s]+', text.strip())
            words = [w for w in raw_words if w]
            lines.append({
                'folio': folio, 'line': lineno, 'lang': lang,
                'words': words
            })
    return folios, lines

def main():
    folios, lines = parse()
    # статистика чистоты
    all_words = [w for ln in lines for w in ln['words']]
    uncertain = [w for w in all_words if '?' in w or '*' in w]
    clean_lines = []
    for ln in lines:
        cw = [w for w in ln['words'] if '?' not in w and '*' not in w and w]
        if cw:
            clean_lines.append({**ln, 'words': cw})
    data = {'folios': folios, 'lines': lines}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    # быстрый отчёт
    print("Фолио:", len(folios))
    print("Строк текста:", len(lines))
    print("Всего словоформ (токенов, вкл. неясные):", len(all_words))
    print("Токенов с неясными глифами (?/*):", len(uncertain),
          f"({100*len(uncertain)/len(all_words):.1f}%)")
    clean = [w for w in all_words if '?' not in w and '*' not in w]
    print("Чистых токенов:", len(clean))
    print("Уникальных чистых типов:", len(set(clean)))
    langs = collections.Counter(ln['lang'] for ln in lines)
    print("Строк по языку Currier:", dict(langs))
    # токены по языку
    tokA = [w for ln in lines if ln['lang']=='A' for w in ln['words'] if '?' not in w and '*' not in w]
    tokB = [w for ln in lines if ln['lang']=='B' for w in ln['words'] if '?' not in w and '*' not in w]
    print(f"Чистых токенов A: {len(tokA)} (типов {len(set(tokA))})")
    print(f"Чистых токенов B: {len(tokB)} (типов {len(set(tokB))})")
    print("Пример строки f1r.1:", lines[0]['words'][:12])

if __name__ == '__main__':
    main()
