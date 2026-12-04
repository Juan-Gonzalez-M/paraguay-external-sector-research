#!/usr/bin/env python3
"""Fetch or verify the two FRED series used as external controls (not redistributed).

  TWEXBGSMTH  Nominal Broad U.S. Dollar Index, monthly
  VIXCLS      CBOE Volatility Index, daily close aggregated to the monthly average (FRED aggregation)

Files go to data/cache/ (gitignored) and must match the SHA-256 of the vintage used for the published
results (recorded below and in MANIFEST.csv). FRED series are revised or extended over time, so a later
download normally differs: in that case the script stops and nothing is overwritten; the evaluation then
runs without the controls (models 'full' and 'fundamentals' are skipped, never silently replaced).

  download_fred.py --verify   only check the files already in the cache (no network access)
  download_fred.py            download what is missing or does not match, then verify
"""
import hashlib, sys, urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
CACHE = PROJECT / 'data' / 'cache'
FILES = {
    'FRED_TWEXBGSMTH.csv': ('https://fred.stlouisfed.org/graph/fredgraph.csv?id=TWEXBGSMTH',
                            '61a7924159f2d7ccc306d958a25d4ce0e71a27f92983c288d5b9ffc520e74c6f'),
    'FRED_VIXCLS_M_avg.csv': ('https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS&fq=Monthly&fam=avg',
                              'c7add1b33e9c1836f44bd997e0e36f2351f6a41267c42e538800d61144ebf09b'),
}


def sha(b): return hashlib.sha256(b).hexdigest()


def main():
    verify_only = '--verify' in sys.argv[1:]
    bad = 0
    for name, (url, want) in FILES.items():
        path = CACHE / name
        if path.is_file() and sha(path.read_bytes()) == want:
            print('ok', name); continue
        if verify_only:
            print('MISSING OR DIFFERENT', name); bad += 1; continue
        req = urllib.request.Request(url, headers={'User-Agent': 'research-replication-downloader'})
        try:
            body = urllib.request.urlopen(req, timeout=120).read()
        except OSError as e:
            print('DOWNLOAD FAILED', name, '-', e); bad += 1; continue
        if sha(body) != want:
            print('MISMATCH', name, 'downloaded', sha(body), 'expected', want, '- not stored'); bad += 1; continue
        CACHE.mkdir(parents=True, exist_ok=True); path.write_bytes(body); print('ok (downloaded)', name)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
