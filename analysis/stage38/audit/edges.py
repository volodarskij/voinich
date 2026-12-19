"""Приближённый наклон внешних границ листа на снимке."""
from multiprocessing import Pool
from PIL import Image
import numpy as np
from audit import S, write, read


def border(a):
    t = np.linspace(.20,.80,151)
    cols = np.rint(t*a.shape[1]).astype(int)
    # Отвергаем одиночные всплески яркости и пропущенные границы.
    light = a[:a.shape[0]//5,cols] > 80
    line = np.argmax(light[:-4] & light[2:-2] & light[4:],axis=0)
    good = line>0
    i,j = np.triu_indices(len(t),50)
    ok = good[i]&good[j]
    return np.median((line[j[ok]]-line[i[ok]])/(cols[j[ok]]-cols[i[ok]])) if ok.sum()>50 else np.nan


def one(p):
    with Image.open(S/'cache'/(p+'.jpg')) as im:
        a = np.asarray(im.convert('L'))
    top = border(a)
    bottom = -border(a[::-1])
    outer = -border(a.T) if p.endswith('v') else border(a.T[::-1])
    value = np.nanmedian([top, bottom, outer])
    return dict(p=p, top=top, bottom=bottom, outer=outer, median=value)


if __name__ == '__main__':
    with Pool(4) as worker:
        out = worker.map(one, sorted({r['p'] for r in read(S/'ink/all.tsv')}))
    write('edges.tsv',out)
    print('Нет угла', [t['p'] for t in out if not np.isfinite(t['median'])])
