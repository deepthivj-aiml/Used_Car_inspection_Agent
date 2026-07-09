import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from models.bargain_scorer import calculate_bargain_metrics


class BargainScorerTests(unittest.TestCase):
    def test_calculate_bargain_metrics_returns_expected_ranges(self):
        listing = {
            "asking_price": 32000,
            "days_on_market": 60,
            "condition_score": 82,
            "battery_health_pct": 88,
            "source": "Carvana",
            "location": "Phoenix, AZ",
        }

        metrics = calculate_bargain_metrics(
            listing=listing,
            fair_value=30000,
            budget=32000,
            oem_cpo_price=34000,
        )

        self.assertEqual(metrics["budget_status"], "within_budget")
        self.assertGreaterEqual(metrics["bargain_score"], 0)
        self.assertLessEqual(metrics["bargain_score"], 10)
        self.assertEqual(metrics["recommended_offer"], 31500)
        self.assertEqual(metrics["walk_away_price"], 31500)


if __name__ == "__main__":
    unittest.main()
