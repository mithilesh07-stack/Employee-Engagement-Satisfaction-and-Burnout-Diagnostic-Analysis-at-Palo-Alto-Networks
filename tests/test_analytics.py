"""Unit tests validating engagement indexing, burnout stratification, and manager alerts."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analytics import (
    burnout_risk_breakdown,
    commute_breakdown,
    department_breakdown,
    manager_action_alerts,
    overtime_breakdown,
    role_engagement_breakdown,
    stayed_vs_left_comparison,
    travel_breakdown,
)
from src.data_loader import load_engagement_data
from src.kpis import compute_engagement_kpis


class EngagementBurnoutTests(unittest.TestCase):
    """Verify correctness of engagement, burnout, and workload diagnostics."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.dataset = load_engagement_data()
        cls.df = cls.dataset.processed

    def test_validation_and_normalization(self) -> None:
        self.assertEqual(len(self.df), 1470)
        self.assertEqual(self.dataset.imputed_nulls, 0)
        self.assertTrue((self.df["EngagementIndex"] >= 0.0).all())
        self.assertTrue((self.df["EngagementIndex"] <= 100.0).all())
        self.assertTrue((self.df["SatisfactionStabilityScore"] >= 0.0).all())
        self.assertTrue((self.df["SatisfactionStabilityScore"] <= 100.0).all())

    def test_burnout_risk_stratification(self) -> None:
        high = self.df[self.df["BurnoutRiskLevel"] == "High"]
        low = self.df[self.df["BurnoutRiskLevel"] == "Low"]
        self.assertEqual(len(high), 126)
        self.assertTrue((high["OverTime"] == "Yes").all())
        self.assertTrue((high["WorkLifeBalance"] <= 2).all())
        self.assertTrue((low["OverTime"] == "No").all())
        self.assertTrue((low["WorkLifeBalance"] >= 3).all())

        b_df = burnout_risk_breakdown(self.df)
        self.assertEqual(len(b_df), 3)
        self.assertEqual(int(b_df["Employees"].sum()), 1470)

    def test_kpis_and_stayed_vs_left(self) -> None:
        kpis = compute_engagement_kpis(self.df)
        self.assertEqual(kpis.headcount, 1470)
        self.assertEqual(kpis.active_headcount, 1233)
        self.assertGreater(kpis.burnout_attrition_multiplier, 3.0)

        svl = stayed_vs_left_comparison(self.df)
        self.assertEqual(len(svl), 2)
        stayed_eng = float(svl.loc[svl["AttritionLabel"] == "Stayed", "EngagementIndex"].iloc[0])
        left_eng = float(svl.loc[svl["AttritionLabel"] == "Left", "EngagementIndex"].iloc[0])
        self.assertGreater(stayed_eng, left_eng)

        empty_kpis = compute_engagement_kpis(self.df.iloc[0:0])
        self.assertEqual(empty_kpis.headcount, 0)
        self.assertIsNone(empty_kpis.burnout_attrition_multiplier)

    def test_workload_and_manager_alerts(self) -> None:
        self.assertEqual(len(overtime_breakdown(self.df)), 2)
        self.assertEqual(len(travel_breakdown(self.df)), 3)
        self.assertEqual(len(commute_breakdown(self.df)), 3)
        self.assertEqual(len(department_breakdown(self.df)), 3)
        self.assertEqual(len(role_engagement_breakdown(self.df)), 9)

        alerts = manager_action_alerts(self.df, engagement_cutoff=50.0)
        self.assertGreater(len(alerts), 300)
        self.assertTrue((alerts["Attrition"] == 0).all())


if __name__ == "__main__":
    unittest.main()
