import tempfile
import unittest
from pathlib import Path
import pandas as pd
from analysis import clean, summarize, COLUMNS

class TripValidation(unittest.TestCase):
    def test_rides_and_station_denominator(self):
        valid = ["1", "2020-04-01 10:00", "2020-04-01 10:30", "member", "classic_bike", None]
        rows = [valid, valid, ["2", "2020-04-01 11:00", "2020-04-01 11:10", "casual", "electric_bike", "A"],
                ["3", "2020-04-01 11:00", "2020-04-01 10:10", "casual", "electric_bike", "A"],
                ["4", "2021-04-01 10:00", "2021-04-01 10:10", "member", "classic_bike", "A"],
                ["5", "2020-04-01 11:00", "2020-04-01 11:10", "casual", "electric_bike", "A"],
                ["5", "2020-04-01 11:00", "2020-04-01 11:20", "casual", "electric_bike", "A"]]
        data, audit = clean(pd.DataFrame(rows, columns=COLUMNS))
        self.assertEqual(audit["eligible_rides"], 2)
        self.assertEqual(audit["missing_start_station"], 1)
        self.assertEqual(audit["exact_duplicates"], 1)
        self.assertEqual(audit["conflicting_id_rows"], 2)
        self.assertEqual(audit["invalid_or_outside_period"], 2)
        with tempfile.TemporaryDirectory() as directory:
            summary = summarize(data, Path(directory))
            self.assertEqual(summary.loc["member", "median_minutes"], 30)
            self.assertEqual(summary.rides.sum(), 2)
            self.assertTrue((Path(directory)/"rider_patterns.png").exists())
            self.assertTrue((Path(directory)/"weekly_rider_bike_mix.png").exists())
            weekly = pd.read_csv(Path(directory)/"weekly_bike_type_rider.csv")
            self.assertEqual(weekly.rides.sum(), 2)
            self.assertAlmostEqual(weekly.total_minutes.sum(), 40)
            self.assertEqual(set(weekly.bike_type), {"classic_bike", "electric_bike"})

if __name__ == "__main__":
    unittest.main()
