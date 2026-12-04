#!/usr/bin/env python3
"""Fetch the UN Statistics Division M49 overview page and build the origin correspondence from it.

Source (recorded): URL below, vintage retrieved on 2026-10-12, SHA-256 below. The page is stored as
data/download/m49/<sha256>.html (not versioned). A local copy with the same SHA-256 is used as is;
otherwise the page is downloaded and kept only if its SHA-256 matches. If the UN has since changed the
page, or there is no network and no verified local copy, the script stops with a message.

The author's label assignment (data/ASIGNACION_ORIGEN.csv: customs origin label -> ISO alpha-2 code)
is versioned; the M49 country names and codes are not. They are read from the verified page and
written to data/download/m49/CORRESPONDENCIA_ORIGEN.csv (not versioned), which the verifier checks.
"""
import csv, hashlib, sys, urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
URL = 'https://unstats.un.org/unsd/methodology/m49/overview/'
RETRIEVED = '2026-10-12'
SHA = 'b9048114f6e7f2abda83bf03d4263c9d7cd1bd7230e3d0461025ee7839a7a1fb'

folder = PROJECT / 'data/download/m49'
dest = folder / f'{SHA}.html'
assignment = PROJECT / 'data/ASIGNACION_ORIGEN.csv'
built = folder / 'CORRESPONDENCIA_ORIGEN.csv'


def sha(b):
    return hashlib.sha256(b).hexdigest()


if dest.exists() and sha(dest.read_bytes()) == SHA:
    print('ok (verified local copy)', dest.relative_to(PROJECT))
else:
    try:
        req = urllib.request.Request(URL, headers={'User-Agent': 'research-replication-downloader'})
        body = urllib.request.urlopen(req, timeout=120).read()
    except Exception as e:
        sys.exit(f'M49 DOWNLOAD FAILED ({type(e).__name__}): project 45 needs network access to fetch {URL}, '
                 f'or a local copy saved as {dest.relative_to(PROJECT)} with SHA-256 {SHA}.')
    got = sha(body)
    if got != SHA:
        sys.exit(f'MISMATCH: M49 page sha256 {got} differs from the recorded vintage {SHA} '
                 f'(retrieved {RETRIEVED}); the results refer to that vintage.')
    folder.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(body)
    print('ok', dest.relative_to(PROJECT))

import pandas as pd  # parses the page only

un = pd.read_html(dest)[0].dropna(subset=['ISO-alpha2 Code']).set_index('ISO-alpha2 Code')
with assignment.open(newline='', encoding='utf8') as f:
    rows = list(csv.DictReader(f))
cols = ['origen_original', 'iso_alpha2', 'pais_m49', 'm49', 'metodo', 'evidencia_fuente',
        'sha256_evidencia', 'archivo_ejemplo', 'estado_revision']
missing = sorted({r['iso_alpha2'] for r in rows} - set(un.index))
if missing:
    sys.exit(f'M49 page lacks ISO alpha-2 codes {missing}')
with built.open('w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, cols, lineterminator='\n')
    w.writeheader()
    for r in rows:
        if r['sha256_evidencia'] != SHA:
            sys.exit(f"{r['origen_original']}: evidence hash differs from the recorded M49 vintage")
        u = un.loc[r['iso_alpha2']]
        w.writerow({**r, 'pais_m49': u['Country or Area'], 'm49': str(int(u['M49 Code']))})
print('ok', built.relative_to(PROJECT), len(rows), 'labels')
