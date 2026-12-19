"""Fetch Yale IIIF regions byte-for-byte, recording coordinates, identifiers and hashes."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile

BASE = Path(__file__).resolve().parent
SAMPLES = {
    # local name: Yale IIIF service image ID, region in native pixels, size
    'f2r': (1006078, '1650,1740,850,900', 'full'),
    'f2v': (1006079, '280,1710,990,915', 'full'),
    'f2r-detail': (1006078, '1870,2140,302,141', 'full'),
    'f2v-detail': (1006079, '590,2135,302,141', 'full'),
    'f2r-label': (1006078, '2250,1310,300,225', 'full'),
    'f2r-an': (1006078, '1010,2720,615,196', 'full'),
    'f4r': (1006082, '1440,2600,510,720', 'full'),
    'f7r': (1006088, '490,3280,680,278', 'full'),
    'f99v': (1006247, '1750,1520,525,760', 'full'),
    'f99v-row': (1006247, '740,1520,1900,760', '950,'),
    'f23v-ios': (1006119, '675,1225,735,255', 'full'),
    'f66r-rot': (1006192, '1800,580,420,198', 'full'),
    'f1v': (1006077, '795,1100,372,500', 'full'),
    'f9v-right': (1006093, '2220,710,460,485', 'full'),
    'f9v-left': (1006093, '1250,850,420,435', 'full'),
    'f20r': (1006112, '1320,3210,425,453', 'full'),
    'f29r': (1006130, '1330,2790,375,585', 'full'),
    'f32r': (1006136, '1820,1680,295,390', 'full'),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true', help='fetch missing regions')
    parser.add_argument('--remote', action='store_true', help='compare all files with fresh IIIF responses')
    args = parser.parse_args()
    buf = io.StringIO()
    table = csv.writer(buf, delimiter='\t', lineterminator='\n')
    table.writerow(['file', 'folio', 'scan', 'x', 'y', 'w', 'h', 'size', 'sha256', 'url'])
    dest = BASE / 'scans'
    dest.mkdir(exist_ok=True)
    explorer = BASE / '../refs/explorer.zip'
    for name, (identifier, region, size) in SAMPLES.items():
        folio = name.split('-')[0]
        service = f'https://collections.library.yale.edu/iiif/2/{identifier}'
        url = f'{service}/{region}/{size}/0/default.jpg'
        out = dest / (name + '.jpg')
        x, y, w, h = map(int, region.split(','))
        if explorer.exists():
            with zipfile.ZipFile(explorer) as z:
                m = json.loads(z.read(f'data/v1/folio/{folio}.json'))
            assert m['service'] == service and x+w <= m['width'] and y+h <= m['height']
        if args.remote or (args.fetch and not out.exists()):
            data = subprocess.check_output(['curl', '-fsSL', '--retry', '3', '--max-time', '60', url])
            assert data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9'), url
            if args.fetch and not out.exists():
                out.write_bytes(data)
            if data != out.read_bytes():
                raise ValueError(f'IIIF response differs: {out.name}')
        digest = hashlib.sha256(out.read_bytes()).hexdigest()
        table.writerow([out.name, folio, identifier, x, y, w, h, size, digest, url])
    manifest = BASE / 'scans.tsv'
    if manifest.exists():
        if manifest.read_text() != buf.getvalue():
            raise ValueError('Mismatch against scans.tsv')
    elif args.fetch:
        manifest.write_text(buf.getvalue())
    else:
        raise FileNotFoundError(manifest)
    print(f'{len(SAMPLES)} IIIF regions match {manifest.name}')


if __name__ == '__main__':
    main()
