import json
import unittest
from pathlib import Path

import pandas as pd

from metrics import enrich, national_series


ROOT = Path(__file__).resolve().parents[1]


class PulseChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.states = pd.read_csv(ROOT / "data/states.csv")
        cls.districts = pd.read_csv(ROOT / "data/districts.csv")

    def test_keys_and_geography(self):
        self.assertFalse(self.states.duplicated(["year", "quarter", "state"]).any())
        self.assertFalse(self.districts.duplicated(["year", "quarter", "state", "district"]).any())
        shapes = json.loads((ROOT / "assets/indian-states.geojson").read_text())
        norm = lambda value: value.casefold().replace(" and ", " & ").replace("-", " ").strip()
        self.assertEqual({norm(s) for s in self.states.state}, {norm(f["properties"]["name"]) for f in shapes["features"]})

    def test_latest_source_total(self):
        """This fixture is copied from the source map country Q3 2026 file."""
        row = self.states.query("year == 2026 and quarter == 3 and state == 'andhra pradesh'").iloc[0]
        self.assertEqual(int(row.transactions), 3416150940)
        self.assertAlmostEqual(row.amount_inr, 4652761985246.209, delta=0.05)

    def test_growth_uses_same_region_and_matching_prior_period(self):
        enriched = enrich(self.states)
        target = enriched.query("year == 2026 and quarter == 3 and state == 'andhra pradesh'").iloc[0]
        prior = self.states.query("year == 2025 and quarter == 3 and state == 'andhra pradesh'").iloc[0]
        self.assertAlmostEqual(target.transactions_yoy, (target.transactions / prior.transactions - 1) * 100)
        first = enriched.query("year == 2018 and quarter == 1")
        self.assertTrue(first.transactions_yoy.isna().all())
        national = national_series(self.states)
        latest = national.query("year == 2026 and quarter == 3").iloc[0]
        self.assertEqual(latest.transactions, self.states.query("year == 2026 and quarter == 3").transactions.sum())


if __name__ == "__main__":
    unittest.main()
