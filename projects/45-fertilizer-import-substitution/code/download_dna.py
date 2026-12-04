#!/usr/bin/env python3
"""Download the 120 monthly item-level customs files (DNA Paraguay open data, 2015-2024).

Each file is streamed from the public portal, its size and SHA-256 (of the plain CSV)
are checked against data/download/dna_inventory_2015_2024.csv (the vintage retrieved on
2026-09-23), and it is stored gzip-compressed (mtime=0) under data/download/raw/.
A file whose bytes differ from the inventory is NOT accepted: the publisher may have
revised it, and the results in this repository refer to the inventoried vintage.

Usage: python3 code/download_dna.py [--only YEAR/MONTH ...]
Existing verified files are skipped, so the script can be re-run after an interruption.
"""
import argparse, csv, gzip, hashlib, os, sys, time, urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
INVENTORY = PROJECT / 'data/download/dna_inventory_2015_2024.csv'
RAW = PROJECT / 'data/download'
CHUNK = 2 ** 20


def plain_sha_of_gz(path):
    h, n = hashlib.sha256(), 0
    with gzip.open(path, 'rb') as g:
        for b in iter(lambda: g.read(CHUNK), b''):
            h.update(b); n += len(b)
    return h.hexdigest(), n


def fetch(row, attempts=4):
    dest = RAW / row['path']
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + '.part')
    for k in range(1, attempts + 1):
        try:
            h, n = hashlib.sha256(), 0
            req = urllib.request.Request(row['url'], headers={'User-Agent': 'research-replication-downloader'})
            with urllib.request.urlopen(req, timeout=600) as r, open(part, 'wb') as raw_out:
                with gzip.GzipFile(filename='', mode='wb', fileobj=raw_out, compresslevel=6, mtime=0) as out:
                    for b in iter(lambda: r.read(CHUNK), b''):
                        h.update(b); n += len(b); out.write(b)
            if n != int(row['bytes']) or h.hexdigest() != row['sha256']:
                part.unlink(missing_ok=True)
                raise SystemExit(f"MISMATCH {row['path']}: bytes {n} vs {row['bytes']}, sha256 {h.hexdigest()} vs {row['sha256']}."
                                 " The publisher's file differs from the inventoried vintage; not accepted.")
            os.replace(part, dest)
            return n
        except SystemExit:
            raise
        except Exception as e:  # network errors: retry
            part.unlink(missing_ok=True)
            print(f"  retry {k}/{attempts} {row['path']}: {e}", file=sys.stderr, flush=True)
            time.sleep(10 * k)
    raise SystemExit(f"FAILED {row['path']} after {attempts} attempts")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*', default=None, help='YEAR/MONTH keys, e.g. 2024/DICIEMBRE')
    a = ap.parse_args()
    rows = list(csv.DictReader(INVENTORY.open()))
    assert len(rows) == 120, len(rows)
    if a.only:
        rows = [r for r in rows if '/'.join(r['path'].split('/')[2:4]) in set(a.only)]
    for i, row in enumerate(rows, 1):
        dest = RAW / row['path']
        if dest.exists():
            s, n = plain_sha_of_gz(dest)
            if s == row['sha256'] and n == int(row['bytes']):
                print(f"{i}/{len(rows)} ok (cached) {row['path']}", flush=True)
                continue
            dest.unlink()
        t = time.monotonic(); n = fetch(row)
        print(f"{i}/{len(rows)} ok {row['path']} {n/1e6:.1f} MB in {time.monotonic()-t:.0f}s", flush=True)
    print('ALL VERIFIED', flush=True)


if __name__ == '__main__':
    main()
