import unittest
import pandas as pd
from logic import (
    validate_workout_data, calculate_weekly_metrics,
    calculate_personal_bests, calculate_consistency, validate_ai_plan
)

class FitnessCoachTests(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame([
            {"date":"2026-06-01","exercise":"Squat","sets":3,"reps":10,"weight_kg":20,"duration_min":0,"effort":6},
            {"date":"2026-06-03","exercise":"Push-up","sets":3,"reps":12,"weight_kg":0,"duration_min":0,"effort":5},
        ])

    def test_01_valid_data(self):
        self.assertTrue(validate_workout_data(self.df)[0])

    def test_02_empty_data(self):
        self.assertFalse(validate_workout_data(self.df.iloc[0:0])[0])

    def test_03_missing_column(self):
        self.assertFalse(validate_workout_data(self.df.drop(columns=["effort"]))[0])

    def test_04_effort_too_high(self):
        bad = self.df.copy(); bad.loc[0, "effort"] = 11
        self.assertFalse(validate_workout_data(bad)[0])

    def test_05_negative_weight(self):
        bad = self.df.copy(); bad.loc[0, "weight_kg"] = -1
        self.assertFalse(validate_workout_data(bad)[0])

    def test_06_invalid_date(self):
        bad = self.df.copy(); bad.loc[0, "date"] = "not-a-date"
        self.assertFalse(validate_workout_data(bad)[0])

    def test_07_weekly_volume(self):
        weekly = calculate_weekly_metrics(self.df)
        self.assertEqual(int(weekly.iloc[0]["weekly_volume"]), 66)

    def test_08_consistency(self):
        self.assertEqual(calculate_consistency(self.df), 2)

    def test_09_personal_best(self):
        best = calculate_personal_bests(self.df)
        self.assertEqual(float(best.loc[best.exercise == "Squat", "best_weight_kg"].iloc[0]), 20.0)

    def test_10_plan_within_limit(self):
        ok, _, _ = validate_ai_plan(
            [{"day":"Monday","exercise":"Squat","sets":3,"reps":11}], 30
        )
        self.assertTrue(ok)

    def test_11_plan_over_limit(self):
        ok, _, _ = validate_ai_plan(
            [{"day":"Monday","exercise":"Squat","sets":4,"reps":10}], 30
        )
        self.assertFalse(ok)

    def test_12_first_week_no_history_plan_rejected(self):
        ok, _, _ = validate_ai_plan(
            [{"day":"Monday","exercise":"Squat","sets":1,"reps":1}], 0
        )
        self.assertFalse(ok)

    def test_13_invalid_plan_shape(self):
        ok, _, _ = validate_ai_plan([{"day":"Monday","exercise":"Squat","sets":2}], 30)
        self.assertFalse(ok)

if __name__ == "__main__":
    unittest.main()
