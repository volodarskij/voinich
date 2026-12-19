"""Extract the body of the archived Latin Wikisource books in stage61/sources."""
import html
import re


def extract(raw):
    # All local editions put the title and metadata before this marker.
    # The body can include text in lists, tables, pre or directly in a div.
    marker = '<div title="beginning"></div>'
    if raw.count(marker) != 1:
        raise ValueError('Expected one Wikisource beginning marker')
    text = raw.split(marker, 1)[1]
    text = re.split(r'<!--|<ol class="references"|<h2 id="Signa_ponderum"', text, maxsplit=1)[0]
    # The navigation tables and heading divs in these snapshots are flat.
    # Keep other tables, which include quotations in Isidore XVII.
    text = re.sub(r'<table class="ws-noexport"[^>]*>.*?</table>', ' ', text, flags=re.S)
    text = re.sub(r'<div class="mw-heading [^"]+">.*?</div>', ' ', text, flags=re.S)
    text = re.sub(r'<sup\b[^>]*>.*?</sup>', '', text, flags=re.S)
    text = re.sub(r'</?(?:p|div|br|li|dd|pre|td|tr|table|h2)\b[^>]*>', ' ', text)
    text = html.unescape(re.sub(r'<[^>]+>', '', text))
    text = text.replace('Re-review this revision', '')
    text = re.sub(r'^\s*Artium libri VI - XIII\s+De medicina libri VIII\b', '', text)
    return re.findall(r'[^\W\d_]+', text.lower())
