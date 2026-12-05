
import unittest

from decision_engine import DecisionEngine


class TestDecisionEngine(unittest.TestCase):

    def setUp(self):
        self.engine = DecisionEngine()

    def test_selects_highest_scoring_action(self):
        options = [
            {"action": "evade", "score": 50},
            {"action": "move_to_safety", "score": 80}
        ]

        result = self.engine.select_action("John", options)

        self.assertEqual(result["action"], "move_to_safety")

    def test_records_decision_count(self):
        self.engine.select_action(
            "John",
            [{"action": "evade", "score": 70}]
        )

        summary = self.engine.get_evaluation_summary("John")

        self.assertEqual(summary["total_decisions"], 1)

    def test_records_action_counts(self):
        self.engine.select_action(
            "John",
            [{"action": "evade", "score": 70}]
        )

        summary = self.engine.get_evaluation_summary("John")

        self.assertEqual(summary["action_counts"]["evade"], 1)

    def test_calculates_average_score(self):
        self.engine.select_action(
            "John",
            [{"action": "evade", "score": 60}]
        )

        self.engine.select_action(
            "John",
            [{"action": "safety", "score": 80}]
        )

        summary = self.engine.get_evaluation_summary("John")

        self.assertEqual(summary["average_score"], 70)

    def test_records_performance_metric(self):
        self.engine.record_metric("John", "distance_from_threat", 5)
        self.engine.record_metric("John", "distance_from_threat", 7)

        summary = self.engine.get_evaluation_summary("John")

        self.assertEqual(
            summary["metrics"]["distance_from_threat"], 6
        )

    def test_clear_history(self):
        self.engine.select_action(
            "John",
            [{"action": "evade", "score": 70}]
        )

        self.engine.clear_history()

        self.assertEqual(self.engine.decision_history, [])
        self.assertEqual(self.engine.evaluation_data, {})


if __name__ == "__main__":
    unittest.main()
