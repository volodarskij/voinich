"""CoReMA local TEI reader. Retain print coordinates and supplied expansions separately."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
import gzip, hashlib, csv, re, unicodedata as ud
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "stage35" / "history"
ID = "{http://www.w3.org/XML/1998/namespace}id"
def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f, delimiter="\t")
def write(path, fields, rows):
    with open(HERE / path, "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, delimiter="\t", lineterminator="\n")
        out.writerow(fields.split())
        out.writerows(rows)

def basic(s):
    return "".join(a for a in ud.normalize("NFD", s.lower()) if a.isalpha())

def norm(s):
    t = basic(s).replace("ß","ss").translate(str.maketrans("vyjpb","uiibb"))
    for x,y in (("ai","ei"),("th","t"),("cz","z"),("tz","z"),("ck","k")):
        t = t.replace(x,y)
    return re.sub(r"(.)\1+", r"\1", t)

DE = {norm(x) for x in "die den das dem der des das daz vnd oder mit ein eine einer einen einem zu so du es dar von in man durch an als dann".split()}

@dataclass(slots=True)
class Token:
    loc:str
    first:bool
    expanded:str
    base:str
    norm:str
    flags:str
    def mark(self):
        return ("|" if self.first else "") + self.expanded

class Reader:
    def __init__(self, ms, join=True):
        self.join = join
        self.ms = ms
        self.tokens = {}
        self.seg = None
        self.page = self.lb = self.col = "?"
        self.rank = self.n = 0
        self.chars = []
        self.flags = set()

    def flush(self):
        if not self.chars: return
        text = "".join(c for c,f in self.chars)
        base = "".join(c for c,f in self.chars if not f)
        pos,first = self.start
        self.rank += int(self.start_page_line == (self.page,self.lb,self.col))
        key = norm(text)
        if self.seg and key:
            token = Token(pos, first, text, base, key, ",".join(sorted(self.flags)))
            self.tokens[self.seg].append(token)
        self.chars.clear()
        self.flags.clear()

    def push(self, s, flags):
        if not s: return
        for c in s:
            if c.isalpha():
                if not self.chars:
                    self.start_page_line = self.page,self.lb,self.col
                    self.start = (f"{self.page}/{self.col}/{self.lb}/{self.rank+1}",self.rank==0)
                if self.start_page_line != (self.page,self.lb,self.col) and self.rank == 0:
                    self.rank = 1
                self.chars.append((c, bool(flags & {"ex","supplied"})))
                self.flags.update(flags - {"w"})
            elif ud.category(c).startswith("M") or ud.category(c)=="Co":
                continue
            elif "w" not in flags:
                self.flush()

    def node(self, x, flags=frozenset()):
        tag = x.tag.rsplit("}",1)[-1]
        if (self.join and tag=="g" and x.get("ref")=="#verbar" and len(self.chars)==1
                and self.chars[0][0].isupper() and self.flags & {"hi","supplied"}):
            self.flags.add("joined")
            return
        if tag in {"note","fw","am","metamark","listTranspose"}: return
        if tag=="del" or (tag=="supplied" and x.get("reason")=="list"):
            for z in x.iter():
                if z.tag in ("lb","pb","cb"): self.node(z)
            return
        if tag in {"pb","cb","lb"}:
            if "w" not in flags: self.flush()
            if tag=="pb":
                self.page = x.get(ID,x.get("n","?"))
                self.col = "-"
                self.lb = "?"
            if tag=="cb": self.col = x.get("n","?")
            if tag=="lb": self.lb = x.get("n","?")
            self.rank = 0
            return
        new = tag=="seg" and not x.get("type") and self.seg is None
        if new:
            self.flush()
            self.n+=1
            self.seg=f"{self.ms}.{self.n:04d}"
            self.tokens[self.seg]=[]
        if tag in {"abbr","ex","supplied","add","hi","w","unclear","sic","mod"}:
            flags = flags | {tag}
        if tag=="supplied": flags = flags | {x.get("reason","?")}
        if x.get("style")=="heading" or x.get("type")=="heading": flags = flags | {"heading"}
        if x.get("rend") and "RED" in x.get("rend"): flags = flags | {"red"}
        self.push(x.text,flags)
        for z in x:
            self.node(z,flags)
            self.push(z.tail,flags)
        if new:
            self.flush()
            self.seg=None

def clean(e):
    return " ".join(" ".join(e.itertext()).split()) if e is not None else ""

def documents():
    for src in read(SRC / "sources.tsv"):
        ms = src["id"]
        data = gzip.decompress((SRC / "raw" / (ms+".xml.gz")).read_bytes())
        if hashlib.sha256(data).hexdigest() != src["sha256"]: raise ValueError(ms)
        r = ET.fromstring(data)
        for x in r.iter(): x.tag=x.tag.rsplit("}",1)[-1]
        yield ms,src,r

def corpus(save=False, join=True):
    items,meta = {},[]
    for ms,src,r in documents():
        parser = Reader(ms, join)
        parser.node(r.find(".//body"))
        tokens = parser.tokens
        keep = {k:v for k,v in tokens.items() if len(v)>=24 and sum(t.norm in DE for t in v[12:])>=2}
        items.update(keep)
        if save:
            publication = r.find(".//publicationStmt")
            license = {x.get("n"):x.get("target") for x in publication.findall(".//licence")}
            meta.append([ms,len(tokens),len(keep),src["title"],clean(r.find(".//editionStmt/editor")),
                      clean(r.find(".//editionStmt/principal")),clean(publication.find(".//publisher")),
                      license.get("text"),license.get("facsimile"),src["url"],src["sha256"]])
    if save:
        write("sources_used.tsv","ms segments eligible title editor principal publisher text_license image_license source sha256",meta)
    return items

if __name__=="__main__":
    recipes=corpus(True)
    print(len(recipes),sum(map(len,recipes.values())))
