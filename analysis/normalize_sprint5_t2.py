#!/usr/bin/env python3

import csv
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/sprint5/partial"
SOURCE = OUT / "sources/T2"

RAW = Path.home() / "workspaces/m4-urllc/results/raw/T2"


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def read_json(path):
    return json.loads(path.read_text())


def write_csv(path, rows):

    fields = list(dict.fromkeys(
        key for row in rows for key in row
    ))

    with path.open("w", newline="") as f:

        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def rtt_kpis(rtts):

    ordered = sorted(rtts)

    assert ordered

    return {
        "rtt_mean_ms": round(statistics.mean(rtts), 6),
        "rtt_p95_ms": round(
            ordered[math.ceil(0.95 * len(ordered)) - 1], 6
        ),
        "jitter_ms": round(statistics.pstdev(rtts), 6)
    }


def command_kpis(path):

    rows = read_csv(path)

    sent = len(rows)

    assert sent > 0
    assert all(r["perdu"] in ("0", "1") for r in rows)

    assert [int(r["seq"]) for r in rows] == list(range(sent))

    lost = sum(int(r["perdu"]) for r in rows)

    rtts = [
        (int(r["t_recu_ns"]) - int(r["t_envoi_ns"])) / 1e6
        for r in rows if r["perdu"] == "0"
    ]

    assert all(rtt >= 0 for rtt in rtts)

    assert abs(sent - 6000) <= 60

    timestamps = [int(r["t_envoi_ns"]) for r in rows]

    assert all(
        b > a for a, b in zip(timestamps, timestamps[1:])
    )

    cadence = (
        (timestamps[-1] - timestamps[0])
        / (sent - 1) / 1e6
    )

    assert abs(cadence - 10) <= 0.1

    result = {
        "service": "urllc",
        "protocol": "UDP",
        "direction": "DL_UL",
        "sent_commands": sent,
        "received_commands": sent - lost,
        "lost_commands": lost,
        "loss_percent": round(100 * lost / sent, 6),
        "actual_cadence_ms": round(cadence, 6),
        **rtt_kpis(rtts)
    }

    return result, rtts


def main():

    original = read_csv(SOURCE / "runs.csv")

    runs = []
    flows = []
    differences = []

    for run in original:

        run_id = run["run_id"]
        directory = RAW / run_id

        base = {
            "run_id": run_id,
            "campaign": "T2",
            "profile": "2x5",
            "scenario": run["scenario"],
            "cranes": 3,
            "repetition": run["repetition"],
            "capacity_ul_mbps": run["capacity_ul_mbps"],
            "data_type": "real"
        }

        video = []
        commands = []
        pooled_rtts = []

        for crane in range(1, 4):

            for camera in range(1, 3):

                name = f"crane{crane}_camera{camera}"

                kpi = read_json(
                    directory / "kpi" / f"{name}_kpi.json"
                )

                row = {
                    **base,
                    **kpi,
                    "source_data_type": kpi.get("data_type"),
                    "data_type": "real",
                    "flow_id": name,
                    "service": "video"
                }

                flows.append(row)
                video.append(row)

            name = f"crane{crane}_urllc"

            kpi, rtts = command_kpis(
                directory / "raw" / f"{name}.csv"
            )

            row = {
                **base,
                "flow_id": name,
                **kpi
            }

            flows.append(row)
            commands.append(row)
            pooled_rtts.extend(rtts)

        sent = sum(r["sent_commands"] for r in commands)
        received = sum(r["received_commands"] for r in commands)
        lost = sum(r["lost_commands"] for r in commands)

        rtt = rtt_kpis(pooled_rtts)

        resources = read_json(
            directory / "monitoring/resource_summary.json"
        )

        updated = {
            **run,
            **base,
            "video_total_mbps": round(sum(
                r["throughput_mbps"] for r in video
            ), 6),
            "urllc_sent_commands": sent,
            "urllc_received_commands": received,
            "urllc_lost_commands": lost,
            "urllc_loss_percent": round(
                100 * lost / sent, 6
            ),
            "urllc_rtt_mean_ms": rtt["rtt_mean_ms"],
            "urllc_rtt_p95_ms": rtt["rtt_p95_ms"],
            "urllc_jitter_ms": rtt["jitter_ms"],
            "rtt_aggregation": "pooled_received_echoes",
            "cpu_mean_percent": resources["cpu_mean_percent"],
            "cpu_max_percent": resources["cpu_max_percent"],
            "ram_mean_percent": resources["ram_mean_percent"],
            "cpu_saturation_percent":
                resources["cpu_saturation_percent"]
        }

        for field in (
            "video_total_received_mbps",
            "urllc_sent_commands",
            "urllc_received_commands",
            "urllc_lost_commands",
            "urllc_loss_percent",
            "urllc_rtt_mean_ms",
            "urllc_rtt_p95_ms",
            "urllc_jitter_ms",
            "cpu_mean_percent",
            "cpu_max_percent",
            "ram_mean_percent"
        ):

            original_value = float(run[field])

            new_field = (
                "video_total_mbps"
                if field == "video_total_received_mbps"
                else field
            )

            recalculated = float(updated[new_field])

            if not math.isclose(
                original_value, recalculated,
                rel_tol=0, abs_tol=0.0001
            ):

                differences.append({
                    "run_id": run_id,
                    "field": field,
                    "original": original_value,
                    "recalculated": recalculated
                })

        runs.append(updated)

    assert len(runs) == 27
    assert len(flows) == 243

    write_csv(SOURCE / "runs_recalculated.csv", runs)
    write_csv(SOURCE / "flows.csv", flows)

    with (OUT / "t2_kpi_differences.csv").open(
        "w", newline=""
    ) as f:

        writer = csv.DictWriter(f, fieldnames=[
            "run_id", "field", "original", "recalculated"
        ])

        writer.writeheader()
        writer.writerows(differences)

    print("=== RECONSTRUCTION KPI T2 ===")
    print("Experiences :", len(runs))
    print("Flux video :", sum(
        f["service"] == "video" for f in flows
    ))
    print("Flux URLLC :", sum(
        f["service"] == "urllc" for f in flows
    ))
    print("Differences :", len(differences))

    for row in differences[:20]:
        print(row)


if __name__ == "__main__":
    main()
