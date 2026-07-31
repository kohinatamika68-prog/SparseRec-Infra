import unittest

from sparserec_infra.metrics import classification_report, ranking_report


class MetricTests(unittest.TestCase):
    def test_macro_f1_and_confusion_matrix_are_computed(self):
        result = classification_report(
            ["new", "new", "active", "active"],
            ["new", "active", "active", "active"],
        )
        self.assertAlmostEqual(result["accuracy"], 0.75)
        self.assertIn("new", result["per_class"])
        self.assertEqual(result["confusion_matrix"]["new"]["active"], 1)

    def test_ranking_metrics_use_top_k(self):
        cases = [
            {"relevant_item": "a", "ranking": ["x", "a", "z"]},
            {"relevant_item": "b", "ranking": ["b", "x", "z"]},
            {"relevant_item": "c", "ranking": ["x", "z", "c"]},
        ]
        result = ranking_report(
            cases,
            "ranking",
            k=2,
            catalog_size=5,
            min_samples=3,
        )
        self.assertAlmostEqual(result["recall_at_k"], 2 / 3, places=6)
        self.assertEqual(result["status"], "PASS")

    def test_small_segment_is_unverifiable(self):
        result = ranking_report(
            [{"relevant_item": "a", "ranking": ["a"]}],
            "ranking",
            k=1,
            catalog_size=1,
            min_samples=2,
        )
        self.assertEqual(result["status"], "UNVERIFIABLE")


if __name__ == "__main__":
    unittest.main()
