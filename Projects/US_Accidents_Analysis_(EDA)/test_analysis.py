"""Small fictional records exercise logic without the private/local original CSV."""
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from analysis import FIELDS, load_and_profile, summarize, run


class TestAnalysis(unittest.TestCase):
    def fixture(self):
        rows = [
            ["A", 2, "Springfield", "AA", "2019-01-07 08:00:00", 38, -90, "Fair"],
            ["B", 3, "Springfield", "BB", "2019-01-13 10:00:00", 39, -91, "Fair"],
            ["B", 2, "Springfield", "AA", "invalid", 99, -91, None],
            ["D", 2, "Los Angeles", "CA", "2020-02-03 09:00:00", 34, -118, "Rain"],
            ["E", 3, "New York", "NY", "2020-02-09 16:00:00", 40, -74, "Snow"],
            [None, None, None, "AA", "2020-02-03 09:00:00", None, None, "Rain"],
        ]
        df = pd.DataFrame(rows, columns=FIELDS)
        df["Additional_Source_Field"] = [None, 1, 2, None, None, 3]
        return df

    def test_full_profile_in_chunks(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "fiction.csv"
            self.fixture().to_csv(file, index=False)
            data, profile = load_and_profile(file, chunksize=2)
            self.assertEqual(len(data), 6)
            self.assertEqual(len(profile), 9)
            self.assertEqual(profile.loc["Additional_Source_Field", "missing_records"], 3)
            self.assertAlmostEqual(profile.loc["Additional_Source_Field", "missing_percent"], 50)

    def test_nonadditive_denominators_and_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "fiction.csv"
            self.fixture().to_csv(file, index=False)
            data, profile = load_and_profile(file, chunksize=2)
            r = summarize(data, profile)
            s = r["summary"]
            self.assertEqual(s["records"], 6)
            self.assertEqual(s["valid_times"], 5)
            self.assertEqual(s["known_city_and_state"], 5)
            self.assertEqual(s["known_weather"], 5)
            self.assertEqual(s["valid_coordinates"], 4)
            self.assertEqual(s["repeated_nonmissing_id_rows_beyond_first"], 1)
            self.assertEqual(s["missing_ids"], 1)
            self.assertEqual(r["city_counts"].loc["Springfield, AA"], 2)
            self.assertEqual(r["legacy_city_name_counts"].loc["Springfield"], 3)
            self.assertEqual(r["city_volume_tiers"]["records"].sum(), 5)
            self.assertEqual(r["city_volume_tiers"]["locations"].sum(), 4)
            self.assertEqual(s["locations_with_one_record"], 3)
            self.assertEqual(r["comparison_city_counts"].loc["New York, NY", "known_severity"], 1)
            self.assertEqual(r["hourly_counts"].sum(), 5)
            self.assertEqual(r["weekday_counts"].sum(), 5)
            self.assertAlmostEqual(r["weekday_hourly_mix"]["Monday"].sum(), 100)
            self.assertAlmostEqual(r["weekday_hourly_mix"]["Sunday"].sum(), 100)
            self.assertTrue(pd.isna(r["monthly_counts"].loc[pd.Period("2019-02")]))
            self.assertTrue(pd.isna(r["year_month_counts"].loc[1, 2020]))
            self.assertEqual(r["weather_counts"].sum(), 5)

    def test_all_portable_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            file = path / "fiction.csv"
            self.fixture().to_csv(file, index=False)
            run(file, path / "outputs")
            self.assertEqual(len(list((path / "outputs/figures").glob("*.png"))), 15)
            self.assertTrue((path / "outputs/tables/city_counts.csv").is_file())
            self.assertFalse((path / "outputs/tables/coordinates.csv").exists())
            self.assertEqual(json.loads((path / "outputs/summary.json").read_text())["records"], 6)

    def test_sparse_input_no_invented_observations(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            file = path / "sparse.csv"
            pd.DataFrame([["A", None, None, None, "invalid", None, None, None]], columns=FIELDS).to_csv(file, index=False)
            data, profile = load_and_profile(file)
            r = summarize(data, profile)
            self.assertEqual(r["summary"]["known_weather"], 0)
            self.assertTrue(r["weekday_hourly_mix"].isna().all().all())
            self.assertTrue(r["monthly_counts"].empty)
            self.assertTrue(r["coordinates"].empty)


if __name__ == "__main__":
    unittest.main()
