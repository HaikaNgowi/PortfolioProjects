"""Fictional fixture; no actual accident records are used here."""
import tempfile
import unittest
from pathlib import Path
import pandas as pd
from analysis import run, FIELDS


class TestAnalysis(unittest.TestCase):
    def test_report_counts_and_static_outputs(self):
        rows = [
            ["Springfield", "AA", "2020-01-06 08:00:00", 38, -90, "Fair"],
            ["Springfield", "BB", "2020-01-12 10:00:00", 39, -91, "Fair"],
            ["Springfield", "AA", "invalid", 99, -91, None],
            [None, "AA", "2020-02-03 09:00:00", None, None, "Rain"],
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            csv = path / "fictional.csv"
            pd.DataFrame(rows, columns=FIELDS).to_csv(csv, index=False)
            summary, missing, cities, hourly, weekdays, mix, monthly, weather, coords = run(csv, path / "outputs")
            self.assertEqual(summary["records"], 4)
            self.assertEqual(summary["valid_times"], 3)
            self.assertEqual(summary["known_city_and_state"], 3)
            self.assertEqual(summary["known_weather"], 3)
            self.assertEqual(summary["valid_coordinates"], 2)
            self.assertEqual(cities.to_dict(), {"Springfield, AA": 2, "Springfield, BB": 1})
            self.assertEqual(hourly.sum(), 3)
            self.assertEqual(weekdays.sum(), 3)
            self.assertEqual(monthly.sum(), 3)
            self.assertEqual(weather.sum(), 3)
            self.assertEqual(list(mix.sum()), [100, 100])
            self.assertEqual(len(list((path / "outputs").glob("*.png"))), 7)
            self.assertTrue((path / "outputs" / "summary.json").is_file())


if __name__ == "__main__":
    unittest.main()
