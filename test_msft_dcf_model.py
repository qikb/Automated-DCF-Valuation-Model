"""Independent checks for the June 2026 Microsoft DCF. Run with python -m unittest -v."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from msft_dcf_model import Inputs, analyze, forecast, history, operating_case, value


class TestMicrosoft(unittest.TestCase):
    """Test the underlying cash flows, valuation bridge, sensitivities and bad inputs."""

    @classmethod
    def setUpClass(cls):
        """Load the source data and calculate the common test case once."""
        cls.h, cls.a = history(), Inputs()
        cls.last = cls.h.iloc[-1]
        cls.f, cls.v, cls.cases, cls.grid = analyze(cls.h, cls.a)

    def test_reported_history(self):
        """Reconcile three years of reported cash generation and asset purchases."""
        np.testing.assert_equal(self.h.cash_after_capex.values, [74071, 71611, 66987])
        self.assertEqual(self.last.investment, 115948 + 24608 + 26700 - 6900)
        self.assertEqual(self.last.ebit, 155237)
        self.assertEqual(self.last.revenue, 331839)

    def test_operating_forecast(self):
        """Check segment buildup and the asset and cash identities in every year."""
        f = self.f
        self.assertEqual(len(f), 10)
        self.assertAlmostEqual(f.revenue.iloc[0], 139996*1.14 + 137791*1.27 + 54052*.98)
        np.testing.assert_allclose(f.revenue, f.productivity_sales + f.cloud_sales + f.pc_sales)
        np.testing.assert_allclose(f.ebit, f.productivity_ebit + f.cloud_ebit + f.pc_ebit)
        np.testing.assert_allclose(f.opening_ppe.iloc[1:], f.closing_ppe.iloc[:-1])
        np.testing.assert_allclose(f.closing_ppe - f.opening_ppe,
                                   f.capex_including_leases - f.depreciation)
        self.assertAlmostEqual(f.amortization.sum(), 18609)
        np.testing.assert_allclose(f.fcff, f.ebit*.8 - f.closing_ppe + f.opening_ppe
                                   + f.amortization - f.change_in_working_capital)

    def test_discount_and_bridge(self):
        """Independently discount ten cash flows and a long stream of growing cash payments."""
        equity = 7427 * 373.02
        debt = 9227 + 31067 + 4290 + 62304
        rate = (equity*.09165 + debt*.04152) / (equity + debt)
        self.assertAlmostEqual(self.v["wacc"], rate)
        explicit = sum(cf/(1+rate)**t for t, cf in enumerate(self.f.fcff, 1))
        self.assertAlmostEqual(self.v["pv_forecast"], explicit)
        next_cf = self.f.ebit.iloc[-1]*.8*1.03*(1-.03/.23)
        terminal = sum(next_cf*1.03**t/(1+rate)**(11+t) for t in range(1000))
        self.assertAlmostEqual(self.v["pv_terminal"], terminal, places=6)
        price = (explicit + terminal + 76843 + 36348 - debt) / 7453
        self.assertAlmostEqual(price, self.v["per_share"])
        self.assertEqual(round(price, 2), 395.37)

    def test_case_consistency(self):
        """Make sure the base case matches every table and rates move prices as expected."""
        self.assertAlmostEqual(self.grid.iloc[2, 2], self.v["per_share"])
        self.assertAlmostEqual(self.cases.loc["Base", "per_share"], self.v["per_share"])
        self.assertTrue(self.cases.per_share.is_monotonic_increasing)
        self.assertTrue((np.diff(self.grid, axis=0) < 0).all())
        self.assertTrue((np.diff(self.grid, axis=1) > 0).all())
        self.assertEqual(self.cases.wacc.nunique(), 1)
        self.assertEqual(self.cases.terminal_growth.nunique(), 1)

    def test_market_price(self):
        """Check the reverse DCF price without changing the base forecast."""
        case = operating_case(self.a, cloud_shift=self.v["implied_cloud_growth_shift"])
        cf = forecast(self.last, case)
        self.assertAlmostEqual(value(cf, self.last, case)["per_share"], self.a.close)
        self.assertEqual(cf.cloud_growth.iloc[-1], self.a.cloud_growth[-1])
        self.assertEqual(self.f.cloud_growth.iloc[0], .27)

    def test_invalid_inputs(self):
        """Reject impossible growth rates, truncated forecasts and misstated segment totals."""
        for growth in (-.01, self.v["wacc"], .30):
            with self.assertRaises(ValueError):
                value(self.f, self.last, self.a, growth=growth)
        with self.assertRaises(ValueError):
            value(self.f, self.last, replace(self.a, terminal_return=.02))
        with self.assertRaises(ValueError):
            forecast(self.last, replace(self.a, cloud_margin=(.5,)))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "mismatch.csv"
            self.h.assign(ebit=self.h.ebit + 1).to_csv(path)
            with self.assertRaisesRegex(ValueError, "Segment"):
                history(path)


if __name__ == "__main__":
    unittest.main()
