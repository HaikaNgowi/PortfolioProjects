import unittest
import pandas as pd
import numpy as np
import analysis as a
class TestPortfolio(unittest.TestCase):
    def test_archived_snapshot_reconciles(self):
        r=a.load_returns(True)
        expected={'60/40':(.10106995459777535,.10101757894107324),'Equal weight':(.10314736629064813,.11632156583975274)}
        for name,(c,v) in expected.items():
            m=a.metrics(a.portfolio_returns(r,a.SCENARIOS[name]))
            self.assertAlmostEqual(m['CAGR'],c,places=10)
            self.assertAlmostEqual(m['Annualized volatility'],v,places=10)
    def test_complete_month_range(self):
        r=a.load_returns();self.assertEqual(len(r),122);self.assertEqual(str(r.index[-1].date()),'2026-03-31')
    def test_initial_drawdown(self):
        r=pd.Series([-.1,.05],index=pd.date_range('2020-02-29',periods=2,freq='ME'))
        self.assertAlmostEqual(a.drawdown(r).min(),-.1)
    def test_invalid_weights(self):
        for w in [{'SPY':.5},{'SPY':1.1,'AGG':-.1},{'UNKNOWN':1}]:
            with self.assertRaises(ValueError):a.portfolio_returns(a.load_returns(),w)
    def test_weighted_returns(self):
        r=a.load_returns();np.testing.assert_allclose(a.portfolio_returns(r,a.SCENARIOS['60/40']),.6*r.SPY+.4*r.AGG)
if __name__=='__main__':unittest.main()
