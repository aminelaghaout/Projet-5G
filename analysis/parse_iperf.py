
#!/usr/bin/env python3

import argparse
import json
import math
import sys
from pathlib import Path


def parse_iperf(data):

    if data.get("error"):
        raise ValueError(data["error"])

    protocol = data["start"]["test_start"]["protocol"]

    if protocol.upper() != "UDP":
        raise ValueError("Only UDP tests are supported")

    receiver = data["end"].get("sum_received")

    if not receiver:
        raise ValueError("Receiver statistics are missing")

    duration = float(receiver["seconds"])
    received_bytes = receiver["bytes"]
    packets = receiver["packets"]
    lost_packets = receiver["lost_packets"]
    jitter = float(receiver["jitter_ms"])

    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Invalid test duration")

    for value in (received_bytes, packets, lost_packets):
        if type(value) is not int or value < 0:
            raise ValueError("Invalid packet or byte counter")

    if lost_packets > packets:
        raise ValueError("Invalid packet counters")

    if not math.isfinite(jitter) or jitter < 0:
        raise ValueError("Invalid jitter")

    throughput = (received_bytes * 8) / (duration * 1_000_000)

    loss = (
        (lost_packets / packets) * 100
        if packets > 0 else None
    )

    return {
        "protocol": "UDP",
        "direction": "UL",
        "duration_s": duration,
        "received_bytes": received_bytes,
        "total_packets": packets,
        "lost_packets": lost_packets,
        "throughput_mbps": round(throughput, 6),
        "loss_percent": round(loss, 6) if loss is not None else None,
        "iperf_jitter_ms": round(jitter, 6) if packets > lost_packets else None
    }


def main():

    parser = argparse.ArgumentParser(
        description="Parse iperf3 UDP receiver statistics"
    )

    parser.add_argument("input", type=Path)
    parser.add_argument("--synthetic", action="store_true")

    args = parser.parse_args()

    try:
        with args.input.open(encoding="utf-8") as f:
            data = json.load(f)

        reverse = data["start"]["test_start"].get("reverse", 0)

        if reverse or data["start"]["test_start"].get("bidir", 0):
            raise ValueError("Only uplink tests are supported")

        result = parse_iperf(data)

        result["data_type"] = (
            "synthetic"
            if args.synthetic or data.get("synthetic") is True
            else "unspecified"
        )

        print(json.dumps(result, indent=4, allow_nan=False))

    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
