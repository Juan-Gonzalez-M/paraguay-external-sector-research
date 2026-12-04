import re, tempfile, unittest
from decimal import Decimal
from pathlib import Path
from extraer import decimal, hs6
import check_parity

class SourceFormats(unittest.TestCase):
    def test_decimal_published_conventions(self):
        self.assertEqual(decimal(',25'),Decimal('0.25'))
        self.assertEqual(decimal('1.234,50'),Decimal('1234.50'))
        self.assertEqual(decimal(' 31000,0 '),Decimal('31000'))
        self.assertEqual(decimal(',0'),Decimal('0'))
    def test_missing_and_ambiguous_are_not_zero(self):
        for s in ['', '-', '1,2,3', '1.23', 'NaN', 'Inf']:
            with self.assertRaises(ValueError):decimal(s)
    def test_hs_prefix_is_not_chapter_or_adjacent_product(self):
        self.assertEqual(hs6('3104.20.00.100V'),'310420')
        self.assertEqual(hs6('3104200000'),'310420')
        self.assertEqual(hs6('3104.30.00.000A'),'310430')
        self.assertIsNone(hs6('31'));self.assertIsNone(hs6('texto310420'))


def write(folder, name, text):
    p = Path(folder) / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf8')
    return p


class ParityComparator(unittest.TestCase):
    def compare(self, new, ref):
        with tempfile.TemporaryDirectory() as d:
            return check_parity.compare_csv(write(d, 'new/x.csv', new), write(d, 'ref/x.csv', ref))

    def test_identical_and_within_tolerance_pass(self):
        self.assertTrue(self.compare('a,b\nk,0.5\n', 'a,b\nk,0.5\n')['pass'])
        self.assertTrue(self.compare('a,b\nk,0.5000000000000001\n', 'a,b\nk,0.5\n')['pass'])

    def test_difference_beyond_tolerance_fails(self):
        self.assertFalse(self.compare('a,b\nk,0.5001\n', 'a,b\nk,0.5\n')['pass'])

    def test_identical_non_finite_cells_fail(self):
        for token in ['nan', 'NaN', 'inf', '-inf']:
            self.assertFalse(self.compare(f'a,b\nk,{token}\n', f'a,b\nk,{token}\n')['pass'], token)

    def test_extra_field_in_a_data_row_fails(self):
        self.assertFalse(self.compare('a,b\nk,1,extra\n', 'a,b\nk,1\n')['pass'])
        self.assertFalse(self.compare('a,b\nk,1\n', 'a,b\nk,1,extra\n')['pass'])
        self.assertFalse(self.compare('a,b\nk\n', 'a,b\nk\n')['pass'])


class ReleaseCheck(unittest.TestCase):
    """check_release requires all expected files and fails beyond tolerance."""
    def setUp(self):
        import check_release
        self.cr = check_release
        self.tmp = tempfile.TemporaryDirectory(); d = Path(self.tmp.name)
        self.pub, self.ana, self.dec = d / 'pub', d / 'run/analysis', d / 'run/decomposition'
        for name in self.cr.EXPECTED:
            write(self.pub, name, 'a,b\nk,0.5\n')
            write(self.dec if name in self.cr.DECOMPOSITION else self.ana, name, 'a,b\nk,0.5\n')
        import hashlib
        write(self.pub, 'SHA256SUMS', ''.join(
            f'{hashlib.sha256((self.pub / n).read_bytes()).hexdigest()}  {n}\n' for n in sorted(self.cr.EXPECTED)))

    def tearDown(self): self.tmp.cleanup()

    def run_check(self): return self.cr.check(self.ana, self.dec, self.pub)

    def test_expected_set_has_twelve_files(self):
        self.assertEqual(len(self.cr.EXPECTED), 12)

    def test_complete_identical_run_passes(self):
        self.assertTrue(self.run_check()['pass'])

    def test_missing_file_fails(self):
        (self.dec / 'descomposicion_valor_unitario.csv').unlink()
        out = self.run_check()
        self.assertFalse(out['pass']); self.assertIn('descomposicion_valor_unitario.csv', out['missing_in_run'])

    def test_difference_beyond_tolerance_fails(self):
        write(self.ana, 'episodios.csv', 'a,b\nk,0.6\n')
        self.assertFalse(self.run_check()['pass'])

    def test_last_digit_difference_within_tolerance_passes(self):
        write(self.ana, 'episodios.csv', 'a,b\nk,0.5000000000000000000000000001\n')
        out = self.run_check()
        self.assertTrue(out['pass']); self.assertFalse(out['byte_identical']['episodios.csv'])

    def test_manifest_with_other_file_set_fails(self):
        with (self.pub / 'SHA256SUMS').open('a') as f: f.write('0' * 64 + '  otro.csv\n')
        self.assertFalse(self.run_check()['pass'])

    def test_manifest_missing_a_file_fails(self):
        p = self.pub / 'SHA256SUMS'
        p.write_text(''.join(l + '\n' for l in p.read_text().splitlines() if not l.endswith('soporte.csv')))
        out = self.run_check()
        self.assertFalse(out['pass']); self.assertEqual(out['manifest_missing'], ['soporte.csv'])

    def test_published_file_not_matching_manifest_fails(self):
        write(self.pub, 'soporte.csv', 'a,b\nk,0.7\n')
        self.assertFalse(self.run_check()['pass'])

class ReadmeNumbers(unittest.TestCase):
    """Every number in the project README and in the root README's main-result paragraph is a value
    of paper/numbers.tex (written by paper/make_numbers.py from results/), so the hand-typed README
    cannot drift from results/. Membership check: it compares values, not positions. Exempt: years
    2000-2039, text in backticks or link targets, and the run and provenance constants in EXEMPT."""
    PROJ = Path(__file__).resolve().parent.parent
    NUM = re.compile(r'(?<![\w.])[\u2212+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?(?!\d)'
                     r'|(?<![\w.,])[\u2212+-]?\d+(?:\.\d+)?(?!\w)')
    EXEMPT = {  # not results: counts from the run log, checksums, software versions, disk use
        '13,360,960': 'records in the 120 source files', '66': 'origin labels in the correspondence',
        '256': 'SHA-256', '10': 'base of tolerances 10^-20 and 10^-28', '48,094': 'verifier assertions',
        '11': '11 of 12 CSVs byte-identical in the parity run', '3.9': 'Python/matplotlib version',
        '2.3': 'pandas version', '16.5': 'GB of source files'}

    def tokens(self, text):
        text = text.replace('\\ensuremath{-}', '-').replace('{,}', ',')
        return self.NUM.findall(text)

    @staticmethod
    def value(tok):
        return abs(Decimal(tok.replace('\u2212', '-').replace(',', '').lstrip('+')))

    def missing(self, text, values):
        out = []
        for line in text.splitlines():
            line = re.sub(r'`[^`]*`', '', re.sub(r'\]\([^)]*\)', ']', line))
            for tok in self.tokens(line):
                v = self.value(tok)
                if (v == v.to_integral() and 2000 <= v <= 2039) or tok in self.EXEMPT: continue
                if v not in values: out.append(tok)
        return out

    def test_readme_numbers_come_from_numbers_tex(self):
        tex = self.PROJ / 'paper' / 'numbers.tex'
        if not tex.exists(): self.skipTest('paper/numbers.tex not built; run paper/build.sh first')
        body = re.sub(r'\\newcommand\{\\\w+\}', '', '\n'.join(
            l for l in tex.read_text(encoding='utf8').splitlines() if not l.startswith('%')))
        values = {self.value(t) for t in self.tokens(body)}
        project = (self.PROJ / 'README.md').read_text(encoding='utf8')
        root = (self.PROJ.parent.parent / 'README.md').read_text(encoding='utf8')
        main = re.search(r'\*\*Main result so far.*?(?=\n\s*\n)', root, re.S)
        self.assertIsNotNone(main, 'root README main-result paragraph not found')
        self.assertEqual(self.missing(project, values), [])
        self.assertEqual(self.missing(main.group(0), values), [])
        self.assertTrue(self.missing('R = 0.4781', values))  # a value not in numbers.tex is caught

class Disclosure(unittest.TestCase):
    """Disclosure control of results/ (code/suprimir.py): no kg or fob of a single declaration row is
    published, directly or as the difference of two published figures. Row counts (filas) are
    published for every cell, so each difference below is recomputed with its kg and its row count;
    a difference that is computable in kg must not cover exactly one declaration row."""
    RES = Path(__file__).resolve().parent.parent / 'results'
    DETAIL = {'A': ('anual_origen.csv', None), 'M': ('mensual_origen.csv', 'mes'),
              'P': ('composicion_posicion.csv', 'posicion')}

    @classmethod
    def setUpClass(cls):
        import csv
        cls.t = {k: list(csv.DictReader((cls.RES / f).open(newline='', encoding='utf8')))
                 for k, (f, _) in cls.DETAIL.items()}
        cls.conc = list(csv.DictReader((cls.RES / 'concentracion.csv').open(newline='', encoding='utf8')))
        cls.cand = [r for f in ('candidatos.csv', 'candidatos_sensibilidades.csv', 'episodios.csv')
                    for r in csv.DictReader((cls.RES / f).open(newline='', encoding='utf8'))]

    def cells(self, L):
        s = self.DETAIL[L][1]
        return {(r['poblacion'], r['hs6'], r['anio'], r[s] if s else '', r['origen']):
                (Decimal(r['kg']) if r['kg'] else None, int(r['filas'])) for r in self.t[L]}

    def check(self, what, kg, filas):
        """kg is None when the difference is not computable from published figures."""
        if kg is not None and filas == 1:
            self.fail(f'{what}: kg {kg} of one declaration row recoverable by difference')
        return kg is not None

    def test_no_published_single_row_cell(self):
        for L, rows in self.t.items():
            for r in rows:
                if r['filas'] == '1': self.assertEqual((r['kg'], r['fob']), ('', ''), (L, r))
                self.assertGreaterEqual(int(r['filas']), 1)

    def test_ic04_versus_ic04_ic09(self):
        n = 0
        for L in self.DETAIL:
            c = self.cells(L)
            for (pop, hs, y, s, o), (kg9, f9) in c.items():
                if pop != 'IC04_IC09': continue
                kg4, f4 = c.get(('IC04', hs, y, s, o), (Decimal(0), 0))
                kg = None if kg9 is None or kg4 is None else kg9 - kg4
                n += self.check(f'{L} {hs} {y} {s} {o} IC09 rows', kg, f9 - f4)
        self.assertGreater(n, 1000)

    def residuals(self, L):
        """Per (population, product, year, origin): annual minus the sum over months or positions."""
        a, d, out = self.cells('A'), self.cells(L), {}
        for (pop, hs, y, _, o), (kg, f) in a.items():
            parts = [v for (p2, h2, y2, _, o2), v in d.items() if (p2, h2, y2, o2) == (pop, hs, y, o)]
            kgp = [k for k, _ in parts]
            out[pop, hs, y, o] = (None if kg is None or None in kgp else kg - sum(kgp, Decimal(0)),
                                  f - sum(fp for _, fp in parts))
        return out

    def test_year_versus_months_and_positions(self):
        for L in ('M', 'P'):
            res, n = self.residuals(L), 0
            for (pop, hs, y, o), (kg, f) in res.items():
                n += self.check(f'{L} {pop} {hs} {y} {o} year minus parts', kg, f)
                if pop == 'IC04_IC09':  # and the difference of those residuals between populations
                    kg4, f4 = res.get(('IC04', hs, y, o), (Decimal(0), 0))
                    self.check(f'{L} {hs} {y} {o} residual IC09', None if kg is None or kg4 is None
                               else kg - kg4, f - f4)
            self.assertGreater(n, 300)

    def test_product_total_versus_origins(self):
        a, tot = self.cells('A'), {}
        for r in self.conc:
            tot[r['poblacion'], r['hs6'], r['anio']] = Decimal(r['kg']) if r['kg'] else None
        for key, T in tot.items():
            rows = [v for (p, h, y, _, _), v in a.items() if (p, h, y) == key]
            pub = [k for k, _ in rows if k is not None]
            hidden = sum(f for k, f in rows if k is None)
            self.check(f'{key} total minus published origins',
                       None if T is None else T - sum(pub, Decimal(0)), hidden)
            if key[0] == 'IC04_IC09':  # the IC09-only part of the product total
                T4 = tot.get(('IC04',) + key[1:])
                f9 = sum(f for _, f in rows) - sum(f for (p, h, y, _, _), (_, f) in a.items()
                                                  if (p, h, y) == ('IC04',) + key[1:])
                self.check(f'{key} total IC09 part', None if T is None or T4 is None else T - T4, f9)
        for M in ('M', 'P'):
            d = self.cells(M)
            for key, T in tot.items():
                parts = [v for (p, h, y, _, _), v in d.items() if (p, h, y) == key]
                self.check(f'{key} total minus published {M} cells',
                           None if T is None else T - sum((k for k, _ in parts if k is not None), Decimal(0)),
                           sum(f for k, f in parts if k is None))

    def test_candidate_leader_kg_only_for_published_cells(self):
        """registros_lider_actual is a flag (leader has rows in t), not a count: the leader's kg in t
        and in t+1 is published only if its annual cell is published (so it has two rows or more)."""
        a, n = self.cells('A'), 0
        for r in self.cand:
            for col, y in (('kg_lider_actual', int(r['anio'])), ('kg_lider_t1', int(r['anio']) + 1)):
                v = r[col]
                if v in ('', '0') or not r['lider']: continue
                kg, f = a.get((r['poblacion'], r['hs6'], str(y), '', r['lider']), (None, 0))
                self.assertEqual(kg, Decimal(v), (col, r['poblacion'], r['hs6'], r['anio'], r['lider']))
                self.assertGreaterEqual(f, 2); n += 1
        self.assertGreater(n, 50)


class DisclosureAttack(unittest.TestCase):
    """Negative control (code/ataque_divulgacion.py): the audit's three attacks on results/ -- the
    decomposition terms with the position and annual cells, the maximum share with the leader's cell, and
    the HHI with the sum and sum of squares of the hidden origins -- must not give back a protected cell
    to the output precision. The unsuppressed input is only the oracle; it is not versioned, so the
    attack test is skipped where it is absent. Not an exhaustive search of non-linear channels."""
    RES = Path(__file__).resolve().parent.parent / 'results'
    ORACLE = RES / '_runs' / 'supresion_20261129' / 'entrada_sin_suprimir'

    def test_tested_attacks_recover_nothing(self):
        if not (self.ORACLE / 'anual_origen.csv').exists():
            self.skipTest('unsuppressed input (oracle) not available')
        import ataque_divulgacion
        hits = ataque_divulgacion.attacks(self.RES, self.ORACLE)
        self.assertEqual(hits, [], f'{len(hits)} protected values recovered')

    def test_attack_detects_the_earlier_release(self):
        # Regression: the first suppressed release (before the conservative withholding of the HHI,
        # largest share and decomposition terms) leaked protected cells; the attack must still flag it.
        old = self.RES / '_runs' / 'supresion_20261129' / 'publicado'
        if not (self.ORACLE / 'anual_origen.csv').exists() or not (old / 'anual_origen.csv').exists():
            self.skipTest('earlier release or unsuppressed input (oracle) not available')
        import ataque_divulgacion
        hits = ataque_divulgacion.attacks(old, self.ORACLE)
        self.assertTrue(hits, 'the attack no longer detects the earlier release')
        self.assertEqual({h[0] for h in hits}, {'descomposicion', 'cuota_maxima', 'hhi_par'})
        from collections import Counter
        self.assertEqual(Counter(h[0] for h in hits), Counter({'descomposicion': 2, 'cuota_maxima': 1, 'hhi_par': 34}))

    def test_no_hhi_or_max_share_where_an_origin_is_grouped(self):
        import csv
        rd = lambda f: list(csv.DictReader((self.RES / f).open(newline='', encoding='utf8')))
        grouped = {(r['hs6'], r['anio']) for r in rd('anual_origen.csv') if r['origen'] == 'OTHER_SUPPRESSED'}
        withheld = {(r['hs6'], r['anio']) for r in rd('concentracion.csv') if r['kg'] == ''}
        for r in rd('concentracion.csv'):
            if (r['hs6'], r['anio']) in grouped | withheld:
                self.assertEqual((r['hhi_kg'], r['hhi_fob'], r['cuota_maxima']), ('', '', ''), (r['poblacion'], r['hs6'], r['anio']))
        for f in ('candidatos.csv', 'candidatos_sensibilidades.csv', 'episodios.csv'):
            for r in rd(f):
                t, w = int(r['anio']), int(r['ventana'])
                if (r['hs6'], str(t)) in grouped | withheld: self.assertEqual(r['hhi_actual'], '', (f, r['hs6'], t))
                if any((r['hs6'], str(y)) in grouped | withheld for y in range(t - w, t)):
                    self.assertEqual(r['hhi_previo'], '', (f, r['hs6'], t))
        for r in rd('descomposicion_valor_unitario.csv'):
            if r['entrada_grupos'] == '': self.assertEqual(r['dentro_grupos'] + r['composicion_comunes'] + r['salida_grupos'] + r['residuo'], '')

class FixedBaseFollowUp(unittest.TestCase):
    """results/seguimiento/ (code/seguimiento_base_fija.py): the 2023 follow-up against the fixed 2020-2021
    reference is recomputed from the published anual_origen.csv and soporte.csv and must equal the published
    file byte for byte and its SHA-256; where the leader's 2023 cell is published, both bounds coincide."""
    def test_published_follow_up_is_reproduced(self):
        import seguimiento_base_fija as s
        self.assertTrue(s.check())

    def test_bounds_coincide_when_the_leader_is_published(self):
        import csv, seguimiento_base_fija as s
        for r in csv.DictReader((s.OUT / s.NAME).open(newline='', encoding='utf8')):
            self.assertLessEqual(float(r['sustitucion_min']), float(r['sustitucion_max']))
            if r['lider_publicado'] == 'True':
                self.assertEqual(r['sustitucion_min'], r['sustitucion_max'])

if __name__=='__main__':unittest.main()
