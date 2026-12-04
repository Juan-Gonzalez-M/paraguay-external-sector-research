#!/usr/bin/env python3
"""Offline unit tests (no network, no FRED cache needed). Run: python3 -m unittest discover -s code -p test_03.py"""
import contextlib, io, math, subprocess, sys, tempfile, unittest
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_targets as bt
import forecast as fc
import metrics as mt

CODE = Path(__file__).resolve().parent


def daily(rows):
    return pd.DataFrame({'date': pd.to_datetime([r[0] for r in rows]), 'value': [r[1] for r in rows]})


def synthetic_panel(seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.period_range('2012-06', '2026-08', freq='M')
    n = len(idx)
    base = 5000 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    p = pd.DataFrame({'M': base, 'L': base * np.exp(rng.normal(0, 0.005, n)), 'O': base * np.exp(rng.normal(0, 0.003, n)),
                      'dol': 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n))), 'vix': 15 + rng.uniform(0, 10, n),
                      'soja': 400 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))}, index=idx)
    return p


class TestTargets(unittest.TestCase):
    def test_mean_and_last_of_synthetic_month(self):
        d = daily([('2020-01-30', 1.0), ('2020-02-03', 100.0), ('2020-02-10', 200.0), ('2020-02-28', 300.0),
                   ('2020-03-02', 5.0), ('2020-03-31', 7.0), ('2020-04-01', 9.0)])
        t = bt.monthly_targets(d)
        feb = t.loc[pd.Period('2020-02')]
        self.assertAlmostEqual(feb['mean'], 200.0)
        self.assertEqual(feb['last'], 300.0)
        self.assertEqual(feb['n_days'], 3)

    def test_edge_months_excluded(self):
        d = daily([('2020-01-30', 1.0), ('2020-02-28', 2.0), ('2020-03-31', 3.0), ('2020-04-01', 4.0)])
        t = bt.monthly_targets(d)
        self.assertEqual(list(t['included']), [False, True, True, False])

    def test_more_than_seven_days_rule(self):
        # Feb 2020 has 29 days: last record Feb 21 is 8 days before the end -> excluded; Mar 24 is 7 days -> kept
        d = daily([('2020-01-15', 1.0), ('2020-02-21', 2.0), ('2020-03-24', 3.0), ('2020-04-15', 4.0)])
        t = bt.monthly_targets(d)
        self.assertEqual(int(t.loc[pd.Period('2020-02'), 'days_to_month_end']), 8)
        self.assertFalse(t.loc[pd.Period('2020-02'), 'included'])
        self.assertEqual(int(t.loc[pd.Period('2020-03'), 'days_to_month_end']), 7)
        self.assertTrue(t.loc[pd.Period('2020-03'), 'included'])

    def test_duplicate_dates_rejected(self):
        with self.assertRaises(ValueError):
            bt.monthly_targets(daily([('2020-01-01', 1.0), ('2020-01-01', 2.0)]))


class TestForecasts(unittest.TestCase):
    def setUp(self):
        self.p = synthetic_panel()
        self.t = self.p.index.get_loc(pd.Period('2020-06'))

    def run_cell(self, panel, groups=None):
        out = {}
        for g, spec in fc.GROUPS.items():
            for m in spec['models']:
                if m in ('rw', 'gap'):
                    continue
                out[(g, m)] = fc.fit_predict(panel, g, m, 1, self.t)[0]
        return out

    def test_rw_and_gap_are_trivial(self):
        pred, excl = fc.run(self.p, origins=[pd.Period('2020-06')])
        for g, spec in fc.GROUPS.items():
            sub = pred[(pred.group == g) & (pred.h == 1)]
            rw = sub[sub.model == 'rw'].iloc[0]
            self.assertEqual(rw.pred_level, rw.base_level)
            if 'gap' in spec['models']:
                gp = sub[sub.model == 'gap'].iloc[0]
                self.assertAlmostEqual(gp.pred_level, self.p['L'].iloc[self.t], places=9)

    def test_ar_recovers_exact_linear_rule(self):
        idx = self.p.index
        r = np.zeros(len(idx)); r[0] = 1.0
        for i in range(1, len(idx)):
            r[i] = 0.5 + 0.3 * r[i - 1]            # deterministic AR(1) in 100*log differences
        lvl = 5000 * np.exp(np.cumsum(r) / 100)
        p = self.p.copy(); p['M'] = lvl
        t = idx.get_loc(pd.Period('2020-06'))
        ret = fc.fit_predict(p, 'mean_reconstructed', 'ar', 1, t)[0]
        self.assertAlmostEqual(ret, 0.5 + 0.3 * r[t], places=6)

    def test_embargo_future_mutation_does_not_change_forecasts(self):
        base = self.run_cell(self.p)
        q = self.p.copy()
        rng = np.random.default_rng(5)
        for c in q.columns:
            q.iloc[self.t + 1:, q.columns.get_loc(c)] = rng.uniform(1, 9999, len(q) - self.t - 1)
        self.assertEqual(base, self.run_cell(q))

    def test_truncating_the_future_does_not_change_forecasts(self):
        base = self.run_cell(self.p)
        self.assertEqual(base, self.run_cell(self.p.iloc[:self.t + 1]))

    def test_availability_ignores_current_published_average_and_late_controls(self):
        base = self.run_cell(self.p)
        q = self.p.copy()
        q.iloc[self.t, q.columns.get_loc('O')] = 1.0            # published average of the origin month: not available
        for c in ('dol', 'vix', 'soja'):
            q.iloc[self.t - 1:, q.columns.get_loc(c)] = 12345.0  # controls only up to t-2
        out = self.run_cell(q)
        for k in base:
            if k[0] == 'availability':
                self.assertEqual(base[k], out[k], k)

    def test_availability_labels_are_matured_to_t_minus_1(self):
        ret, n, last, status = fc.fit_predict(self.p, 'availability', 'ar', 1, self.t)
        self.assertEqual(status, 'estimated')
        self.assertLessEqual(last, self.t - 1)
        ret, n, last, status = fc.fit_predict(self.p, 'mean_reconstructed', 'ar', 1, self.t)
        self.assertLessEqual(last, self.t)

    def test_lag2_ignores_published_average_of_t_minus_1_and_controls_of_t_minus_2(self):
        base = self.run_cell(self.p)
        q = self.p.copy()
        q.iloc[self.t - 1:, q.columns.get_loc('O')] = 1.0        # published average of t-1 and t: not available
        for c in ('dol', 'vix', 'soja'):
            q.iloc[self.t - 2:, q.columns.get_loc(c)] = 12345.0  # controls only up to t-3
        out = self.run_cell(q)
        for k in base:
            if k[0] == 'availability_lag2':
                self.assertEqual(base[k], out[k], k)
        self.assertNotEqual(base[('availability', 'ar_gap_published')], out[('availability', 'ar_gap_published')])

    def test_lag2_labels_are_matured_to_t_minus_2(self):
        for h in fc.H_AVAIL:
            ret, n, last, status = fc.fit_predict(self.p, 'availability_lag2', 'ar_gap_published', h, self.t)
            self.assertEqual(status, 'estimated')
            self.assertLessEqual(last, self.t - 2)
            ret1, n1, last1, _ = fc.fit_predict(self.p, 'availability', 'ar_gap_published', h, self.t)
            self.assertEqual(last1, self.t - 1)

    def test_past_data_do_change_forecast(self):
        q = self.p.copy(); q.iloc[self.t - 3, q.columns.get_loc('M')] *= 1.5
        self.assertNotEqual(fc.fit_predict(self.p, 'mean_reconstructed', 'ar', 1, self.t)[0],
                            fc.fit_predict(q, 'mean_reconstructed', 'ar', 1, self.t)[0])

    def test_insufficient_training_is_explicit(self):
        t = self.p.index.get_loc(pd.Period('2013-06'))
        self.assertEqual(fc.fit_predict(self.p, 'mean_reconstructed', 'ar', 1, t)[3], 'insufficient_training')


class TestFredCache(unittest.TestCase):
    def test_cache_with_other_sha256_disables_controls(self):
        with tempfile.TemporaryDirectory() as d:
            for name in bt.FRED_FILES.values():   # well-formed file, but not the vintage recorded in MANIFEST.csv
                Path(d, name).write_text('observation_date,X\n2012-06-01,1.0\n')
            st = bt.fred_cache_status(d)
            self.assertEqual(set(st.values()), {'sha256_mismatch'})
            with contextlib.redirect_stderr(io.StringIO()) as err:
                panel, _, have = bt.build_panel(cache=d)
            self.assertFalse(have)
            self.assertFalse({'dol', 'vix', 'soja'} & set(panel.columns))
            self.assertIn('disabled', err.getvalue())
            pred, excl = fc.run(panel, controls=have, origins=[pd.Period('2020-06')])
            self.assertFalse({'full', 'fundamentals'} & set(pred.model))
            self.assertEqual(set(excl[excl.model.isin(['full', 'fundamentals'])].reason), {'controls_cache_missing'})

    def test_missing_cache_disables_controls(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(set(bt.fred_cache_status(d).values()), {'missing'})
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertFalse(bt.build_panel(cache=d)[2])


class TestMetrics(unittest.TestCase):
    def test_block_interval_of_constant_is_constant(self):
        lo, hi = mt.block_interval(np.full(40, -3.0), 6, np.random.default_rng(1), B=200)
        self.assertEqual((lo, hi), (-3.0, -3.0))

    def test_hac_bandwidth_at_least_h_minus_1(self):
        d = np.random.default_rng(2).normal(size=90)
        self.assertGreaterEqual(mt.hac_dm(d, 12)[0], 11)

    def test_loss_table_oracle(self):
        rows = []
        for i, o in enumerate(['2019-01', '2019-02']):
            for m, pl in (('rw', 100.0), ('gap', 103.0)):
                rows.append(dict(group='g', h=1, origin=o, target_month='x', model=m, base_level=100.0, observed=[102.0, 104.0][i],
                                 pred_return=0.0, pred_level=pl))
        t = mt.loss_table(pd.DataFrame(rows))
        full = t[(t.period == 'full') & (t.model == 'rw')].iloc[0]
        self.assertAlmostEqual(full.rmse, math.sqrt((4 + 16) / 2)); self.assertAlmostEqual(full.bias, 3.0)
        g = t[(t.period == 'full') & (t.model == 'gap')].iloc[0]
        self.assertAlmostEqual(g.rmse, math.sqrt((1 + 1) / 2)); self.assertAlmostEqual(g.bias, 0.0)


class TestVerifier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.rundir = Path(cls.tmp.name)
        panel, _, _ = bt.build_panel(with_controls=False)
        pred, excl = fc.run(panel, controls=False)
        pred.to_csv(cls.rundir / 'predictions.csv', index=False, float_format='%.12g')
        mt.loss_table(pred).to_csv(cls.rundir / 'metrics.csv', index=False, float_format='%.12g')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def verify(self, run):
        return subprocess.run([sys.executable, str(CODE / 'verificar.py'), str(run)], capture_output=True, text=True)

    def test_clean_run_passes(self):
        r = self.verify(self.rundir); self.assertEqual(r.returncode, 0, r.stdout)

    def test_tampered_prediction_is_detected(self):
        d = Path(tempfile.mkdtemp(dir=self.tmp.name))
        df = pd.read_csv(self.rundir / 'predictions.csv')
        df.loc[df.index[10], 'pred_level'] += 5.0
        df.to_csv(d / 'predictions.csv', index=False, float_format='%.12g')
        (d / 'metrics.csv').write_text((self.rundir / 'metrics.csv').read_text())
        r = self.verify(d)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('FAIL:', r.stdout)

    def test_embargo_violation_is_detected(self):
        d = Path(tempfile.mkdtemp(dir=self.tmp.name))
        df = pd.read_csv(self.rundir / 'predictions.csv')
        i = df.index[(df.group == 'availability') & (df.model == 'ar')][0]
        df.loc[i, 'last_label_month'] = df.loc[i, 'origin']
        df.to_csv(d / 'predictions.csv', index=False, float_format='%.12g')
        (d / 'metrics.csv').write_text((self.rundir / 'metrics.csv').read_text())
        r = self.verify(d)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('embargo', r.stdout)

    def test_lag2_embargo_violation_is_detected(self):
        d = Path(tempfile.mkdtemp(dir=self.tmp.name))
        df = pd.read_csv(self.rundir / 'predictions.csv')
        i = df.index[(df.group == 'availability_lag2') & (df.model == 'ar_gap_published') & (df.h == 1)][0]
        o = pd.Period(df.loc[i, 'origin'], 'M')
        df.loc[i, 'last_label_month'] = str(o - 1)               # allowed at lag 1, not at lag 2
        df.to_csv(d / 'predictions.csv', index=False, float_format='%.12g')
        (d / 'metrics.csv').write_text((self.rundir / 'metrics.csv').read_text())
        r = self.verify(d)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('embargo', r.stdout)

    def test_lag2_forecast_leaking_t_minus_1_is_detected(self):
        # replace the lag-2 own-rate forecasts by the lag-1 ones (which use the published average of t-1)
        d = Path(tempfile.mkdtemp(dir=self.tmp.name))
        df = pd.read_csv(self.rundir / 'predictions.csv')
        key = ['h', 'origin', 'model']
        a1 = df[df.group == 'availability'].set_index(key)
        m = (df.group == 'availability_lag2') & (df.model == 'ar_gap_published')
        for c in ('pred_return', 'pred_level'):
            df.loc[m, c] = a1.loc[df.loc[m].set_index(key).index, c].values
        df.to_csv(d / 'predictions.csv', index=False, float_format='%.12g')
        mt.loss_table(df).to_csv(d / 'metrics.csv', index=False, float_format='%.12g')
        r = self.verify(d)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('independent re-estimation', r.stdout)


if __name__ == '__main__':
    unittest.main()
