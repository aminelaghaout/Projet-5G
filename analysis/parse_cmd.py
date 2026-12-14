
#!/usr/bin/env python3

import argparse
import csv
import json
import math
import statistics
import sys
from pathlib import Path


REQUIRED_COLUMNS = {
    "scenario_id",
    "run_id",
    "flow_id",
    "direction",
    "seq",
    "t_send_ns",
    "t_recv_ns",
    "timeout_ms",
    "status",
    "rtt_ms"
}


def calculate_kpis(rtts, sent, lost):

    n = len(rtts)

    if n > 0:
        mean = statistics.mean(rtts)
        jitter = statistics.pstdev(rtts)
        ordered = sorted(rtts)
        p95 = ordered[math.ceil(0.95 * n) - 1]
    else:
        mean = None
        jitter = None
        p95 = None

    loss = 100 * lost / sent if sent > 0 else None

    return {
        "sent_commands": sent,
        "received_commands": n,
        "lost_commands": lost,
        "rtt_mean_ms": round(mean, 6) if mean is not None else None,
        "rtt_p95_ms": round(p95, 6) if p95 is not None else None,
        "jitter_ms": round(jitter, 6) if jitter is not None else None,
        "loss_percent": round(loss, 6) if loss is not None else None
    }


def parse_cmd(path):

    groups = {}

    with Path(path).open(encoding="utf-8-sig", newline="") as f:

        reader = csv.DictReader(f)

        if not REQUIRED_COLUMNS.issubset(reader.fieldnames or []):
            raise ValueError("Required CSV columns are missing")

        for line, row in enumerate(reader, start=2):

            try:
                key = (
                    row["scenario_id"].strip(),
                    row["run_id"].strip(),
                    row["flow_id"].strip()
                )

                if not all(key):
                    raise ValueError("Missing experiment identifiers")

                if row["direction"] != "DL_UL":
                    raise ValueError("Invalid direction")

                seq = int(row["seq"])
                send = int(row["t_send_ns"])
                timeout = float(row["timeout_ms"])
                status = row["status"]

                if seq < 0 or send < 0:
                    raise ValueError("Invalid sequence or timestamp")

                if not math.isfinite(timeout) or timeout <= 0:
                    raise ValueError("Invalid timeout")

                group = groups.setdefault(key, {
                    "sequences": set(),
                    "rtts": [],
                    "sent": 0,
                    "lost": 0
                })

                if seq in group["sequences"]:
                    raise ValueError("Duplicate sequence number")

                if status == "received":

                    recv = int(row["t_recv_ns"])
                    reported_rtt = float(row["rtt_ms"])

                    rtt = (recv - send) / 1_000_000

                    if rtt < 0 or rtt > timeout:
                        raise ValueError("Invalid RTT")

                    if not math.isfinite(reported_rtt):
                        raise ValueError("Non-finite RTT")

                    if not math.isclose(
                        rtt,
                        reported_rtt,
                        rel_tol=0,
                        abs_tol=0.001
                    ):
                        raise ValueError("Inconsistent RTT")

                    group["rtts"].append(rtt)

                elif status == "timeout":

                    if row["t_recv_ns"].strip() or row["rtt_ms"].strip():
                        raise ValueError("Timeout fields must be empty")

                    group["lost"] += 1

                else:
                    raise ValueError("Invalid command status")

                group["sequences"].add(seq)
                group["sent"] += 1

            except (ValueError, TypeError, AttributeError) as error:
                raise ValueError(f"CSV line {line}: {error}") from error

    if not groups:
        raise ValueError("CSV contains no commands")

    results = []

    for key, group in sorted(groups.items()):

        result = {
            "scenario_id": key[0],
            "run_id": key[1],
            "flow_id": key[2],
            "direction": "DL_UL"
        }

        result.update(calculate_kpis(
            group["rtts"],
            group["sent"],
            group["lost"]
        ))

        results.append(result)

    return results


def main():

    parser = argparse.ArgumentParser(
        description="Calculate URLLC command KPIs"
    )

    parser.add_argument("input", type=Path)
    parser.add_argument("--synthetic", action="store_true")

    args = parser.parse_args()

    try:
        results = parse_cmd(args.input)

        output = {
            "data_type": (
                "synthetic" if args.synthetic else "unspecified"
            ),
            "results": results
        }

        print(json.dumps(output, indent=4, allow_nan=False))

    except (OSError, ValueError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
