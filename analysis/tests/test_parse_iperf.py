import unittest
import json
from pathlib import Path

from analysis.parse_iperf import parse_iperf


FIXTURES = Path(__file__).parent / "fixtures"


class TestParseIperf(unittest.TestCase):

    def setUp(self):
        with (FIXTURES / "synthetic_iperf.json").open() as f:
            self.data = json.load(f)

    def test_throughput(self):
        result = parse_iperf(self.data)
        self.assertAlmostEqual(
            result["throughput_mbps"], 0.9504
        )

    def test_packet_loss(self):
        result = parse_iperf(self.data)
        self.assertEqual(result["loss_percent"], 1.0)

    def test_jitter(self):
        result = parse_iperf(self.data)
        self.assertEqual(result["iperf_jitter_ms"], 0.5)

    def test_invalid_duration(self):
        self.data["end"]["sum_received"]["seconds"] = 0

        with self.assertRaises(ValueError):
            parse_iperf(self.data)

    def test_invalid_packet_counters(self):
        self.data["end"]["sum_received"]["lost_packets"] = 2000

        with self.assertRaises(ValueError):
            parse_iperf(self.data)

    def test_invalid_protocol(self):
        self.data["start"]["test_start"]["protocol"] = "TCP"

        with self.assertRaises(ValueError):
            parse_iperf(self.data)


if __name__ == "__main__":
    unittest.main()
