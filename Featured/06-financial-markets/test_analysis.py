"""Tests for the historical archive, formulas, authorized input alternatives and charts."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import analysis as a


class TestPortfolio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = a.load_returns()
        cls.portfolios, cls.kpi, cls.etf_kpi, cls.contributions = a.calculate_scenarios(cls.r)

    def test_archived_snapshot_reconciles(self):
        all_months = a.load_returns(True)
        expected = {
            "60/40": (.10106995459777535, .10101757894107324),
            "Equal weight": (.10314736629064813, .11632156583975274),
        }
        for name, (cagr, volatility) in expected.items():
            m = a.metrics(a.portfolio_returns(all_months, a.SCENARIOS[name]))
            self.assertAlmostEqual(m["CAGR"], cagr, places=10)
            self.assertAlmostEqual(m["Annualized volatility"], volatility, places=10)

    def test_complete_month_range(self):
        self.assertEqual(len(self.r), 122)
        self.assertEqual(str(self.r.index[-1].date()), "2026-03-31")
        self.assertEqual(str(self.r.index[0].date()), "2016-02-29")

    def test_headline_metrics(self):
        np.testing.assert_allclose(
            self.kpi.loc[list(a.SCENARIOS)].to_numpy(),
            [[.095266, .099919, .667626, -.200460],
             [.097868, .115734, .611916, -.215494],
             [.103944, .119789, .641559, -.230058]],
            atol=7e-7,
        )

    def test_initial_drawdown(self):
        returns = pd.Series([-.1, .05], index=pd.date_range("2020-02-29", periods=2, freq="ME"))
        self.assertAlmostEqual(a.drawdown(returns).min(), -.1)

    def test_invalid_weights(self):
        for weights in [{"SPY": .5}, {"SPY": 1.1, "AGG": -.1}, {"UNKNOWN": 1}]:
            with self.assertRaises(ValueError):
                a.portfolio_returns(self.r, weights)

    def test_weighted_returns(self):
        np.testing.assert_allclose(a.portfolio_returns(self.r, a.SCENARIOS["60/40"]),
                                   .6 * self.r.SPY + .4 * self.r.AGG)

    def test_exploratory_normalization(self):
        w = a.normalize_weights(self.r, {"SPY": 40, "AGG": 40, "GLD": 20})
        self.assertAlmostEqual(sum(w.values()), 1)
        self.assertAlmostEqual(w["SPY"], .4)
        self.assertAlmostEqual(w["GLD"], .2)
        with self.assertRaises(ValueError):
            a.normalize_weights(self.r, {"SPY": 0})
        with self.assertRaises(ValueError):
            a.normalize_weights(self.r, {"UNKNOWN": 1})

    def test_rolling_window_and_metrics(self):
        rolling = a.rolling_metrics(self.portfolios["Custom allocation"])
        self.assertTrue(rolling.iloc[:11].isna().all().all())
        self.assertTrue(rolling.iloc[11:].notna().all().all())
        r12 = self.portfolios["Custom allocation"].iloc[:12]
        vol = r12.std(ddof=1) * np.sqrt(12)
        sharpe = (r12.mean() - a.MONTHLY_RF) * 12 / vol
        self.assertAlmostEqual(rolling.iloc[11]["Annualized volatility"], vol)
        self.assertAlmostEqual(rolling.iloc[11]["Sharpe"], sharpe)

    def test_contribution_reconciles(self):
        for name in self.portfolios:
            self.assertAlmostEqual(self.contributions[name].sum(),
                                   a.wealth(self.portfolios[name]).iloc[-1] - 1)
            for asset in a.TICKERS:
                if asset not in a.SCENARIOS[name]:
                    self.assertEqual(self.contributions.loc[asset, name], 0)

    def test_compounded_contribution_hand_calculation(self):
        # Fictional fixture: half invested in a +10% asset, half at 0%;
        # next month the second asset earns +20%, first is flat.
        r = pd.DataFrame({"A": [.10, 0], "B": [0, .20]},
                         index=pd.date_range("2020-02-29", periods=2, freq="ME"))
        c = a.compounded_contribution(r, {"A": .5, "B": .5})
        self.assertAlmostEqual(c["A"], .05)
        self.assertAlmostEqual(c["B"], 1.05 * .10)
        self.assertAlmostEqual(c.sum(), .155)

    def test_complete_authorized_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "returns.csv"
            # This temporary local CSV is not committed or redistributed.
            self.r.to_csv(path)
            np.testing.assert_allclose(a.load_returns(source=path), self.r)
        with self.assertRaises(ValueError):
            a.validate_returns(self.r.iloc[1:])

    def test_daily_adjusted_price_transformation(self):
        # Fictional constant 1% monthly return, for conversion logic only.
        idx = pd.date_range("2016-01-31", "2026-03-31", freq="ME")
        price = 100 * 1.01 ** np.arange(len(idx))
        adjusted = pd.DataFrame({t: price for t in a.TICKERS}, index=idx)
        calculated = a.monthly_returns_from_daily_adjusted_prices(adjusted)
        self.assertEqual(len(calculated), 122)
        np.testing.assert_allclose(calculated, .01, atol=1e-13)
        with self.assertRaises(ValueError):
            a.monthly_returns_from_daily_adjusted_prices(adjusted.drop(idx[5]))

    def test_all_static_chart_exports(self):
        expected = {"spy_growth", "etf_growth", "scenario_growth", "risk_return",
                    "scenario_drawdown", "rolling_custom_risk", "rolling_exploratory_risk",
                    "allocation_pies", "asset_contribution", "correlation_heatmap",
                    "portfolio_overview"}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            a.report(export=path)
            self.assertEqual({p.stem for p in path.glob("*.png")}, expected)
            self.assertTrue(all(p.stat().st_size > 1000 for p in path.glob("*.png")))
            saved = pd.read_csv(path / "compounded_asset_contributions.csv", index_col=0)
            np.testing.assert_allclose(saved, self.contributions, atol=1e-12)

    @unittest.skipUnless(importlib.util.find_spec("plotly"), "Plotly is not installed")
    def test_interactive_chart_objects(self):
        exploratory = a.portfolio_returns(self.r, a.EXPLORATORY_WEIGHTS)
        charts = a.interactive_figures(
            self.r, self.portfolios, self.kpi, self.contributions, a.SCENARIOS,
            self.portfolios["Custom allocation"], exploratory,
        )
        self.assertEqual(len(charts), 10)
        self.assertEqual(len(charts["etf_growth"].data), 6)
        self.assertEqual(len(charts["rolling_custom_risk"].data), 3)
        self.assertEqual(len(charts["allocation_pies"].data), 3)
        self.assertEqual(len(charts["asset_contribution"].data), 3)
        self.assertEqual(len(charts["correlation_heatmap"].data), 1)


if __name__ == "__main__":
    unittest.main()
