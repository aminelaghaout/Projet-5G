#!/usr/bin/env python3

import argparse
import csv
import json
import math
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT / "analysis"))

from parse_iperf import parse_iperf

PILOTS = {
    "B": "20261218T120013_723608Z_B_r01",
    "C": "20261218T143553_114313Z_C_r01"
}


def read_json(path):
    return json.loads(path.read_text())


def analyse_run(directory, scenario):

    metadata = read_json(directory / "metadata.json")

    assert metadata["status"] == "completed"
    assert metadata["scenario"] == scenario

    config = metadata["configuration"]

    assert config["experiment"]["cranes"] == 1
    assert config["experiment"]["duration_s"] == 60
    assert config["traffic"]["cameras_per_crane"] == 2
    assert config["traffic"]["camera_bitrate_mbps"] == 5
    assert config["network"]["aggregate_capacity_mbps"] == 8
    assert config["network"]["pdu_mode"] == "separate"
    assert config["network"]["urllc_priority"] == (scenario == "C")

    video = 0

    for camera in (1, 2):

        flow = f"crane1_camera{camera}"

        data = read_json(
            directory / "raw" / f"{flow}_receiver.json"
        )

        if not data["end"].get("sum_received"):

            summary = data["end"].get("sum", {})

            if summary.get("sender") is False:
                data["end"]["sum_received"] = summary
            else:
                data = read_json(
                    directory / "raw" / f"{flow}.json"
                )

        video += parse_iperf(data)["throughput_mbps"]

    with (directory / "raw/crane1_urllc.csv").open() as f:
        rows = list(csv.DictReader(f))

    rtts = sorted(
        (int(r["t_recu_ns"]) - int(r["t_envoi_ns"])) / 1e6
        for r in rows
        if r["perdu"] == "0"
    )

    sent = len(rows)
    received = len(rtts)

    assert sent > 0
    assert received > 0

    resources = read_json(
        directory / "monitoring/resource_summary.json"
    )

    return {
        "video_mbps": video,
        "sent": sent,
        "received": received,
        "loss_percent": 100 * (sent - received) / sent,
        "rtt_mean_ms": statistics.mean(rtts),
        "rtt_p95_ms": rtts[math.ceil(0.95 * received) - 1],
        "jitter_ms": statistics.pstdev(rtts),
        "cpu_percent": resources["cpu_mean_percent"]
    }


def display_comparison(b, c):

    print("\n=== COMPARAISON B / C ===")

    print(f"{'Indicateur':<28}{'Baseline B':>14}{'Priorite C':>14}")
    print("-" * 56)

    labels = {
        "video_mbps": "Debit video (Mbit/s)",
        "sent": "Commandes envoyees",
        "received": "Commandes recues",
        "loss_percent": "Pertes (%)",
        "rtt_mean_ms": "RTT moyen (ms)",
        "rtt_p95_ms": "RTT p95 (ms)",
        "jitter_ms": "Gigue (ms)",
        "cpu_percent": "CPU moyen (%)"
    }

    for key, label in labels.items():

        print(
            f"{label:<28}"
            f"{b[key]:>14.3f}"
            f"{c[key]:>14.3f}"
        )

    reduction = (
        100 * (b["rtt_mean_ms"] - c["rtt_mean_ms"])
        / b["rtt_mean_ms"]
    )

    print(f"\nReduction observee du RTT : {reduction:.2f} %")

    print("\nLimites :")
    print("- VM limitee a 2 vCPU")
    print("- Une repetition par scenario")
    print("- QoS IP Linux, pas de mesure radio NR")


def main():

    parser = argparse.ArgumentParser(
        description="P5-52 - Demonstration comparative B/C"
    )

    parser.add_argument(
        "--raw-root",
        type=Path,
        default=Path.home() / "workspaces/m5-integration/results/raw"
    )

    args = parser.parse_args()

    start = time.monotonic()

    print("=== PROJET 5G - DEMONSTRATION P5-52 ===")
    print("Mode : SECOURS - RESULTATS PRE-ENREGISTRES")
    print("1 grue - 2 cameras de 5 Mbit/s")
    print("Capacite UL : 8 Mbit/s")
    print("Duree experimentale : 60 secondes")
    print("Commandes : 100 octets / 10 ms")

    results = {}

    for scenario, run_id in PILOTS.items():

        print(f"\nScenario {scenario}")
        print("Run ID :", run_id)

        directory = args.raw_root / run_id

        results[scenario] = analyse_run(directory, scenario)

    display_comparison(results["B"], results["C"])

    print(f"\nDuree de restitution : {time.monotonic() - start:.2f} s")
    print("DEMONSTRATION SECOURS : OK")


if __name__ == "__main__":
    main()
