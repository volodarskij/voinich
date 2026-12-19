"""Reproduce articles.json and audit.tsv from the local Wikisource revision."""
import csv
import hashlib
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parent
SOURCE = BASE / "De_viribus_herbarum.html"
SHA256 = "478347f14b87891a820adcadb7be69364a4c7dcc5290e6824fc5f0000c9f0f76"
WORD = re.compile(r"[^\W\d_]+")

# Explicit alternative names, as spelled in the verse (including any -que).
# These are retrospective annotations, never used to score a heading.
ALIASES = {
    4: ["acalyphe"], 5: ["Scordeon"], 6: ["arnoglossam"], 7: ["piganon"],
    9: ["eviscum"], 11: ["cestron"], 12: ["Bratheos"],
    14: ["Anthemim", "chamaemelum"], 15: ["calamenti"], 17: ["marathrum"],
    18: ["aizon"], 19: ["Andrachne", "pes pulli"], 23: ["Thymbra"],
    24: ["elelisphacus"], 26: ["Struthion"], 31: ["euzomonque"],
    32: ["meconii"], 34: ["Lingua bovis"], 36: ["brassica"],
    42: ["prassion"], 43: ["Illyricam"], 44: ["elnam", "eleniumque"],
    46: ["vulgago"], 50: ["mellisophyllon"], 51: ["Erigeron"],
    54: ["dragonteam"], 55: ["Isatis"], 58: ["ierobotanum", "peristereonque"],
    59: ["gamandrea"], 60: ["strignum"], 61: ["caniculatam"],
    63: ["lapathi"], 64: ["nigellam"], 75: ["indica nardus"],
}

# For one-word titles without literal matches, one attested form per title.
# Atriplex -> attriplicem also needs a spelling change, marked separately.
OTHER_FORMS = {
    2: "Abrotano", 3: "absinthii", 5: "allia", 9: "Althaeam",
    15: "nepetam", 18: "acidulam", 20: "lactucae", 22: "lilia",
    25: "ligustica", 27: "cerefolio", 28: "attriplicem", 30: "nasturtia",
    31: "Erucam", 33: "cepis", 38: "Origani", 41: "Aristolochiae",
    48: "Cypero", 49: "Paeoniam", 50: "barrocum", 53: "centaureae",
    58: "Verbenam", 59: "Chamaedryos", 60: "maurellam", 61: "Jusquiamum",
    72: "Gariofilum", 74: "Costi",
}


def positions(phrase, tokens):
    words = WORD.findall(phrase)
    return [i+1 for i in range(len(tokens)-len(words)+1)
            if tokens[i:i+len(words)] == words]


def extract():
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Expected the archived Wikisource revision, oldid 272959")
    html = raw.decode("utf-8")
    # Restrict parsing to the XHTML fragment containing headings and verse.
    root = ET.fromstring(html[html.index('<div class="text">'):].split("<!--", 1)[0])
    assert len(root) == 155 and root[0].tag == "meta"
    articles, rows = [], []
    line_no = 0
    markers = {}
    for num, (heading, block) in enumerate(zip(root[1::2], root[2::2]), 1):
        assert heading.get("class") == "mw-heading mw-heading2"
        assert block.get("class") == "poem" and len(block) == 1
        title = "".join(heading.find("h2").itertext())
        roman, label = re.fullmatch(r"([IVXL]+)\.\s+([^\.]+)\.", title).groups()
        paragraph = block.find("p")
        first_line = line_no + 1
        lines = [paragraph.text]
        for tag in paragraph:
            if tag.tag == "br":
                lines.append("")
            else:
                assert tag.tag == "span" and tag.get("class") == "plainlinks"
                printed = int(tag.findtext("a/b"))
                markers[line_no + len(lines)] = printed
            lines[-1] += tag.tail or ""
        lines = [line.strip() for line in lines if line.strip()]
        assert all("\n" not in line for line in lines)
        line_no += len(lines)
        text = "\n".join(lines)
        assert not re.search(r"\d|recensere|[<>]", text)
        article = {"id": f"macer-{num:02d}", "label": label, "text": text}
        tokens = WORD.findall(text)
        if num in ALIASES:
            assert all(positions(a, tokens) for a in ALIASES[num])
            article["aliases"] = ALIASES[num]
        articles.append(article)

        words = len(WORD.findall(label))
        literal = positions(label, tokens)
        folded = positions(label.casefold(), [w.casefold() for w in tokens])
        form = OTHER_FORMS.get(num, "")
        assert bool(form) == (words == 1 and not folded)
        if form:
            assert positions(form, tokens)
        kind = ("literal" if folded else "multiword" if words > 1 else
                "spelling_and_inflection" if num == 28 else "inflection")
        rows.append(dict(id=article["id"], source_number=roman, label=label,
                         line_start=first_line, line_end=line_no, label_words=words,
                         text_words=len(tokens), case_sensitive_hits=len(literal),
                         casefold_hits=len(folded), positions_1based=",".join(map(str, folded)),
                         evidence=kind, other_form=form,
                         other_position=positions(form, tokens)[0] if form else ""))
    assert line_no == 2269 and len(markers) == 453
    assert {i: n for i, n in markers.items() if i != n} == {
        55: 65, 1125: 1126, 1570: 1510, 1575: 1515, 1750: 1150}
    assert len({a["label"] for a in articles}) == len(articles) == 77
    return articles, rows


def main():
    articles, rows = extract()
    (BASE / "articles.json").write_text(json.dumps(articles, ensure_ascii=False, indent=2)
                                        + "\n", encoding="utf-8")
    with (BASE / "audit.tsv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("Articles:", len(rows), "body tokens:", sum(r["text_words"] for r in rows))
    for filtered in (rows, [r for r in rows if r["label_words"] == 1]):
        print("N =", len(filtered))
        for key in ("case_sensitive_hits", "casefold_hits"):
            print(key, sum(r[key] > 0 for r in filtered), "articles,",
                  sum(r[key] for r in filtered), "occurrences")

    short = [a for a in articles if len(WORD.findall(a["label"])) == 1]
    n = len(short)
    labels = [a["label"].casefold() for a in short]
    bodies = [WORD.findall(a["text"].casefold()) for a in short]
    for k in (1, 5, 10, 20, 50, 100):
        print(f"First {k} tokens:", sum(lab in body[:k] for lab, body in zip(labels, bodies)))
    off_diag = sum(lab in body for i, lab in enumerate(labels)
                   for j, body in enumerate(bodies) if i != j)
    print(f"Off-diagonal pairs: {off_diag}/{n * (n - 1)}")


if __name__ == "__main__":
    main()
