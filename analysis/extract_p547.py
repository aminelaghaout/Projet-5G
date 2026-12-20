#!/usr/bin/env python3

import csv
import json
import math
import statistics
from pathlib import Path

import pandas as pd

from parse_iperf import parse_iperf

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "results/sprint5/final/manifest.csv"
OUT = ROOT / "results/sprint6"


def read_json(path):
    return json.loads(path.read_text())


def rtt_kpis(rtts):

    if not rtts:
        return {
            "rtt_mean_ms": None,
            "rtt_p95_ms": None,
            "jitter_ms": None
        }

    ordered = sorted(rtts)

    return {
        "rtt_mean_ms": statistics.mean(rtts),
        "rtt_p95_ms": ordered[
            math.ceil(0.95 * len(ordered)) - 1
        ],
        "jitter_ms": statistics.pstdev(rtts)
    }


def command_kpis(path):

    with path.open() as f:
        rows = list(csv.DictReader(f))

    rtts = [
        (int(r["t_recu_ns"]) - int(r["t_envoi_ns"])) / 1e6
        for r in rows
        if r["perdu"] == "0"
    ]

    sent = len(rows)
    received = len(rtts)
    lost = sent - received

    assert sent > 0
    assert all(rtt >= 0 for rtt in rtts)

    return {
        "sent_commands": sent,
        "received_commands": received,
        "lost_commands": lost,
        "loss_percent": 100 * lost / sent,
        **rtt_kpis(rtts)
    }, rtts


def video_kpis(directory, flow_id):

    path = directory / "raw" / f"{flow_id}_receiver.json"

    data = read_json(path)

    if not data["end"].get("sum_received"):

        summary = data["end"].get("sum", {})

        if summary.get("sender") is False:
            data["end"]["sum_received"] = summary
        else:
            data = read_json(
                directory / "raw" / f"{flow_id}.json"
            )

    return parse_iperf(data)


def extract_run(row):

    directory = Path(row["raw_path"])

    metadata = read_json(directory / "metadata.json")

    assert metadata["status"] == "completed"

    cranes = int(row["cranes"])
    cameras = int(row["cameras_per_crane"])

    flows = []
    all_rtts = []

    for crane in range(1, cranes + 1):

        for camera in range(1, cameras + 1):

            flow_id = f"crane{crane}_camera{camera}"

            flows.append({
                "flow_id": flow_id,
                "service": "video",
                **video_kpis(directory, flow_id)
            })

        flow_id = f"crane{crane}_urllc"

        kpis, rtts = command_kpis(
            directory / "raw" / f"{flow_id}.csv"
        )

        flows.append({
            "flow_id": flow_id,
            "service": "urllc",
            **kpis
        })

        all_rtts.extend(rtts)

    video = [f for f in flows if f["service"] == "video"]
    commands = [f for f in flows if f["service"] == "urllc"]

    sent = sum(f["sent_commands"] for f in commands)
    received = sum(f["received_commands"] for f in commands)

    pooled = rtt_kpis(all_rtts)

    resources = read_json(
        directory / "monitoring/resource_summary.json"
    )

    kpis = {
        "video_target_mbps": (
            cranes * cameras * float(row["camera_bitrate_mbps"])
        ),
        "video_total_mbps": sum(
            f["throughput_mbps"] for f in video
        ),
        "urllc_sent_commands": sent,
        "urllc_received_commands": received,
        "urllc_lost_commands": sent - received,
        "urllc_loss_percent": 100 * (sent - received) / sent,
        "urllc_rtt_mean_ms": pooled["rtt_mean_ms"],
        "urllc_rtt_p95_ms": pooled["rtt_p95_ms"],
        "urllc_jitter_ms": pooled["jitter_ms"],
        "rtt_aggregation": "pooled_received_echoes",
        "cpu_mean_percent": resources["cpu_mean_percent"],
        "cpu_max_percent": resources["cpu_max_percent"],
        "ram_mean_percent": resources["ram_mean_percent"],
        "ram_max_percent": resources["ram_max_percent"]
    }

    return kpis, flows


def main():

    with MANIFEST.open() as f:
        manifest = list(csv.DictReader(f))

    assert len(manifest) == 90

    cache = {}
    runs = []
    flows = []

    for row in manifest:

        run_id = row["run_id"]

        if run_id not in cache:
            cache[run_id] = extract_run(row)

        run_kpis, flow_kpis = cache[run_id]

        runs.append({**row, **run_kpis})

        for flow in flow_kpis:
            flows.append({
                **row,
                **flow,
                "data_type": "real"
            })

    assert len(cache) == 81
    assert len(runs) == 90
    assert len(flows) == 837

    OUT.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(runs).to_csv(
        OUT / "kpi_runs.csv", index=False
    )

    pd.DataFrame(flows).to_csv(
        OUT / "kpi_flows.csv", index=False
    )

    print("=== EXTRACTION KPI P5-47 ===")
    print("Experiences brutes analysees :", len(cache))
    print("Entrees de la matrice :", len(runs))
    print("Entrees de flux :", len(flows))
    print("Resultats T1 reutilises :", len(runs) - len(cache))
    print("EXTRACTION : OK")


if __name__ == "__main__":
    main()
