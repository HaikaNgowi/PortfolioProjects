import unittest
import numpy as np
from analysis import inputs,build_benchmark,generate_transactions,analyze,SCREEN_ID
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p,cls.raw=inputs()
        cls.b=build_benchmark(cls.raw)
        cls.tx,cls.events=generate_transactions(cls.p)
        cls.cat,cls.bridge,cls.plan,cls.s=analyze(cls.p,cls.b,cls.tx)
    def test_input(self):
        self.assertEqual(len(self.p),14)
        self.assertEqual(len(self.raw),409)
    def test_estimates(self):
        x=self.b[self.b.series_id==SCREEN_ID]
        self.assertEqual(x.official_ppi.isna().sum(),11)
        self.assertEqual(x.observation_status.eq("Proxy estimate").sum(),11)
        self.assertTrue(x.analysis_ppi.notna().all())
        self.assertTrue(x.official_yoy.tail(11).isna().all())
    def test_source_prices(self):
        x=self.raw[self.raw.series_id=="PCU333415333415E"]
        self.assertAlmostEqual(x.ppi.iloc[-1],275.548)
        self.assertAlmostEqual(x.ppi.iloc[-13],267.315)
    def test_effective_date(self):
        self.assertEqual(len(self.tx),19705)
        self.assertTrue((self.tx.effective_month<=self.tx.month).all())
    def test_matching(self):
        self.assertEqual(self.s.matched.sum(),3)
        self.assertTrue(self.plan.loc[~self.plan.matched,"matched_gap"].isna().all())
        self.assertAlmostEqual(self.s.loc[self.s.matched,"baseline"].sum()/self.s.baseline.sum(),.87698205,places=6)
    def test_fixed_index(self):
        self.assertTrue(np.allclose(self.cat.groupby("category").supplier_index.first(),100))
    def test_bridge(self):
        self.assertTrue(np.allclose(self.bridge.price_effect+self.bridge.volume_mix_effect,self.bridge.spend_25-self.bridge.spend_24))
    def test_quote(self):
        self.assertAlmostEqual(self.s.quote_increment.sum(),1004606.4769,places=2)
        self.assertAlmostEqual(self.s.loc[self.s.matched,"gap"].clip(lower=0).sum(),352954.68572358,places=2)
if __name__=="__main__":unittest.main(verbosity=2)
