import unittest
from pathlib import Path

from analysis.parse_cmd import parse_cmd, calculate_kpis


FIXTURES = Path(__file__).parent / "fixtures"


class TestParseCmd(unittest.TestCase):

    def setUp(self):
        self.result = parse_cmd(
            FIXTURES / "synthetic_cmd.csv"
        )[0]

    def test_mean_rtt(self):
        self.assertEqual(
            self.result["rtt_mean_ms"], 12.0
        )

    def test_p95(self):
        self.assertEqual(
            self.result["rtt_p95_ms"], 14.0
        )

    def test_jitter(self):
        self.assertAlmostEqual(
            self.result["jitter_ms"], 1.632993
        )

    def test_packet_loss(self):
        self.assertEqual(
            self.result["loss_percent"], 25.0
        )

    def test_command_counts(self):
        self.assertEqual(self.result["sent_commands"], 4)
        self.assertEqual(self.result["received_commands"], 3)
        self.assertEqual(self.result["lost_commands"], 1)

    def test_all_commands_lost(self):
        result = calculate_kpis([], 4, 4)

        self.assertEqual(result["loss_percent"], 100.0)
        self.assertIsNone(result["rtt_mean_ms"])
        self.assertIsNone(result["rtt_p95_ms"])
        self.assertIsNone(result["jitter_ms"])

    def test_single_valid_rtt(self):
        result = calculate_kpis([10.0], 1, 0)

        self.assertEqual(result["jitter_ms"], 0.0)
        self.assertEqual(result["rtt_p95_ms"], 10.0)
        self.assertEqual(result["loss_percent"], 0.0)

    def test_no_commands(self):
        result = calculate_kpis([], 0, 0)

        self.assertIsNone(result["loss_percent"])
        self.assertIsNone(result["rtt_mean_ms"])


if __name__ == "__main__":
    unittest.main()
