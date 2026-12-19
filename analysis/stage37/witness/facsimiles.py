"""Re-download exact, uncensored CoReMA IIIF region responses, requiring no image library."""
from corpus import HERE, read, write
from urllib.request import urlopen
from hashlib import sha256
from pathlib import Path
import sys

# rectangles on an 800-wide preview followed by the width of the full leaf
PAGES=[
 ("b4","104r","18–19",20,613,675,778,1685,"562.10.8"),
 ("w1","025r","1–2",56,64,650,210,2135,"562.10.17"),
 ("bs2","301r","b 27–28",400,665,681,798,2250,"562.10.2896"),
 ("h2","198r","25",98,750,710,888,2112,"562.10.57"),
 ("b4","096v","17–19",147,610,799,770,1654,"562.10.8"),
 ("w1","019v","25–27",190,685,752,875,2201,"562.10.17"),
 ("b4","087r","26–27",19,871,735,1041,1656,"562.10.8"),
 ("w1","012v","13–15",197,345,735,512,2232,"562.10.17"),
]
def main():
    directory=HERE/"images"
    directory.mkdir(exist_ok=True)
    metadata={r['ms']:r for r in read(HERE/"sources_used.tsv")}
    table=[]
    for ms,page,line,x,y,x1,y1,w,handle in PAGES:
        src=metadata[ms]
        xywh=",".join(str(round(v*w/800)) for v in (x,y,x1-x,y1-y))
        base="https://gams.uni-graz.at/"
        facs=f"o:corema.{ms}/IMG.{page}"
        url=f"{base}iiif/{facs.replace('/', '%2F')}/{xywh}/full/0/default.jpg"
        path=directory/f"{ms}_{page}.jpg"
        if not path.exists() or "--refresh" in sys.argv:
            with urlopen(url, timeout=60) as response:data=response.read()
            if data[:2]!=b"\xff\xd8" or data[-2:]!=b"\xff\xd9": raise ValueError(url)
            path.write_bytes(data)
        table.append([path.relative_to(HERE),src["title"].removeprefix("Electronic transcription of "),
                      page,line,"CoReMA, GAMS, Universität Graz",src["image_license"],"https://hdl.handle.net/11471/"+handle,
                      base+facs,url,sha256(path.read_bytes()).hexdigest()])
    write("images.tsv","file holding folio lines provider license record leaf region sha256",table)
if __name__=="__main__":main()
