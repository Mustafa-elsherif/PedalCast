import json
import unittest
import pandas as pd
import numpy as np
from forecast import features, radius, ROOT


class TestForecast(unittest.TestCase):
    def test_midnight_boundary(self):
        idx = pd.date_range('2012-01-01', periods=24*40, freq='h')
        data = pd.DataFrame({'cnt': np.arange(len(idx)), 'holiday': 0}, index=idx)
        before = features(data)
        data.iloc[-24:,0] = 999999
        pd.testing.assert_frame_equal(before.iloc[-24:], features(data).iloc[-24:])
        self.assertEqual(before.iloc[-1].lag_7d, len(idx)-169)

    def test_finite_sample_quantile(self):
        self.assertEqual(radius(range(1,21)),19)
        with self.assertRaises(ValueError):
            radius([])

    def test_replay(self):
        m=json.loads((ROOT/'web/metrics.json').read_text())
        data=pd.read_csv(ROOT/'web/replay.csv')
        self.assertTrue(data.timestamp.is_unique)
        self.assertEqual(len(data),m['test'])
        self.assertEqual(m['selected'], min(m['test_metrics'],key=lambda k:sum(v[k] for v in m['validation'])))
        self.assertAlmostEqual((data.actual-data.forecast).abs().mean(),m['test_metrics'][m['selected']]['mae'],places=4)
        self.assertAlmostEqual(data.actual.between(data.lower,data.upper).mean(),m['coverage'])
