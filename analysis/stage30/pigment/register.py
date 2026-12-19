"""Estimate local registration from leaf pigment, without resampling or saving altered images.

Coordinates are local to the two unmodified JPEG responses unless named full_x/full_y.
Selection of marks and windows was exploratory. This is a geometric check, not an ink test.
"""
import csv
from pathlib import Path
import numpy as np
from PIL import Image
from samples import SAMPLES

BASE = Path(__file__).resolve().parent
# Four points on the putative inscription on f2r. The exact starting and ending
# positions of a word are unknown. These are sample points, not identified glyphs.
PROBES = np.array([(300, 494), (377, 462), (407, 456), (445, 436)])
# Six windows with boundaries of the leaf, outside the probed marks.
REGIONS = [(304, 96, 235, 180), (473, 151, 226, 194),
           (140, 317, 135, 225), (490, 315, 236, 176),
           (490, 452, 278, 243), (125, 549, 245, 179)]


def offset(recto, verso, rect):
    """Maximise Pearson correlation for (x,y) -> (s-x,t+y) over integer s,t."""
    x, y, w, h = rect
    left, top = 785, -15
    radius = 90
    # Pixel coordinate indexing is zero based. Reverse *indices* for computation.
    u = recto[y:y+h, x:x+w][:, ::-1]
    bx, by = left - (x+w-1), top + y
    v = verso[by:by+h+radius, bx:bx+w+radius]
    assert bx >= 0 and by >= 0 and v.shape == (h+radius, w+radius)

    def totals(a):
        s = np.pad(a.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        return s[h:, w:]+s[:-h, :-w]-s[:-h, w:]-s[h:, :-w]

    ff = np.fft.rfft2(u-u.mean(), s=v.shape, axes=(0, 1))
    cov = np.fft.irfft2(np.fft.rfft2(v)*ff.conj(), s=v.shape, axes=(0, 1))
    corr = cov[:radius+1, :radius+1] / (u.std()*np.sqrt(u.size*totals(v*v)-totals(v)**2))
    iy, ix = np.unravel_index(corr.argmax(), corr.shape)
    return left+ix, top+iy, corr[iy, ix]


def fit(points):
    return np.linalg.lstsq(points[:, :3], points[:, 3:5], rcond=None)[0]


def origin(side):
    return np.array([int(a) for a in SAMPLES[side][1].split(',')[:2]])


def run():
    a, b = [np.array(Image.open(BASE / 'scans' / f'f2{side}.jpg'), dtype=float) for side in 'rv']
    # Channel difference distinguishes pigment even where ink and parchment vary.
    ra, rb = (im[:, :, 0]-im[:, :, 1] for im in (a, b))
    controls = []
    for rect in REGIONS:
        x, y, w, h = rect
        s, t, corr = offset(ra, rb, rect)
        controls.append([x+(w-1)/2, y+(h-1)/2, 1, s, t, corr])
    controls = np.array(controls)
    params = fit(controls)
    alternatives = np.stack([fit(np.delete(controls, j, axis=0)) for j in range(len(controls))])
    heldout = np.einsum('ij,ijk->ik', controls[:, :3], alternatives)
    errors = np.linalg.norm(heldout-controls[:, 3:5], axis=1)
    with (BASE / 'fit.tsv').open('w') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(['x', 'y', 'w', 'h', 's', 't', 'r', 'loo_offset_error_px'])
        for rect, (_, _, _, s, t, corr), e in zip(REGIONS, controls, errors):
            writer.writerow([*rect, int(s), int(t), round(corr, 4), round(e, 2)])
    # Dark areas on f2v, operationally measured in native green-channel units.
    # A 3x3 neighbourhood reduces isolated grain. Thresholds do not identify ink.
    g = np.lib.stride_tricks.sliding_window_view(b[:, :, 1], (3, 3)).mean(axis=(-1, -2))
    ga = np.lib.stride_tricks.sliding_window_view(a[:, :, 1], (3, 3)).mean(axis=(-1, -2))
    dark = [np.argwhere(g < th)[:, ::-1]+1 for th in [80, 90, 100, 110]]
    # A second fit using the entire leaf as a rigid translation after reflection.
    rigid = offset(ra, rb, (125, 110, 650, 590))[:2]
    print('Offsets from (x, y, 1) @', params.tolist(), 'rigid', tuple(map(int, rigid)))
    with (BASE / 'probe.tsv').open('w') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(['f2r_x', 'f2r_y', 'f2v_x', 'f2v_y', 'f2r_full_x', 'f2r_full_y',
                         'f2v_full_x', 'f2v_full_y', 'd80', 'd90', 'd100', 'd110',
                         'max_shift_loo', 'shift_rigid', 'trough_x', 'trough_y',
                         'trough_green', 'trough_d100'])
        for p in PROBES:
            z = np.append(p, 1)
            off = z @ params
            q = np.round(off+p*[-1, 1]).astype(int)
            distances = [round(np.linalg.norm(d-q, axis=1).min(), 1) for d in dark]
            loo_change = np.linalg.norm(z @ alternatives-off, axis=1).max()
            rigid_change = np.linalg.norm(rigid-off)
            # Sensitivity to picking the centre of a loop versus a dark stroke.
            v, u = np.mgrid[-10:11, -10:11]
            px, py = u+p[0], v+p[1]
            local = ga[py-1, px-1]
            i = np.where(u*u+v*v <= 100, local, 256).argmin()
            trough = np.array([px.flat[i], py.flat[i]])
            tq = np.rint(np.append(trough, 1) @ params+trough*[-1, 1]).astype(int)
            td = np.linalg.norm(dark[2]-tq, axis=1).min()
            writer.writerow([*p, *q, *(p+origin('f2r')), *(q+origin('f2v')), *distances,
                             round(loo_change, 1), round(rigid_change, 1), *trough,
                             round(local.flat[i], 1), round(td, 1)])


if __name__ == '__main__':
    run()
