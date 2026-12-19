"""Write the same new phrase four ways for a local replay, plus a matched empty page."""
import argparse
import os
from generate import generate, lines, np, phrase_packet, table, METHODS
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('text',help='Фраза от 1 до 30 байтов UTF-8')
    parser.add_argument('folder',type=Path,help='Новая папка для пяти страниц и ключей')
    parser.add_argument('--lang',choices=['A','B'],default='A')
    args=parser.parse_args()
    if not 1<=len(args.text.encode())<=30:
        parser.error('Фраза должна занимать от 1 до 30 байтов UTF-8')
    if args.folder.exists():
        parser.error('Укажите новую папку')
    rng=np.random.default_rng()
    pages=[]
    keys=[]
    for mode in METHODS:
        key=os.urandom(35)
        sample=rng.bytes(64)
        packet=phrase_packet(args.text,sample) if mode!='none' else sample
        if mode.endswith('_pad'):
            packet=bytes(a^b for a,b in zip(packet,key))+packet[35:]
        token=rng.bytes(8).hex()
        pages.append(dict(id=token,lang=args.lang,method=mode,source=packet))
        keys.append(dict(id=token,pad=key.hex()))
    rng.shuffle(pages)
    rng.shuffle(keys)
    texts=generate(pages,rng)
    args.folder.mkdir(parents=True)
    (args.folder/'pages.jsonl').write_bytes(lines(texts))
    (args.folder/'pads.tsv').write_bytes(table(keys))
    (args.folder/'answers.tsv').write_bytes(table([
        dict(id=r['id'],method=r['method'],message=args.text if r['method']!='none' else '') for r in pages]))
    print(args.folder.resolve())

if __name__=='__main__':main()
