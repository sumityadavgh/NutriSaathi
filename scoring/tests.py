from unittest import TestCase

from .rules import general_score, insights


class ScoringTests(TestCase):
    def test_grade_a_beats_grade_e(self):
        self.assertGreater(general_score({"nutri_score": "a"})[0],
                           general_score({"nutri_score": "e"})[0])

    def test_no_data_gives_no_score(self):
        self.assertIsNone(general_score({})[0])

    def test_high_sugar_is_flagged(self):
        result = insights({"nutrition": {"sugars": 40}})
        self.assertIn("High in sugar", result["watch_out"])

    def test_missing_data_says_nothing(self):
        self.assertEqual(insights({}), {"watch_out": [], "good_points": []})