#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/sprint5/partial"


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def main():

    runs = read_csv(OUT / "unique_runs.csv")
    inventory = read_csv(OUT / "raw_audit.csv")

    paths = {
        r["run_id"]: Path(r["raw_path"])
        for r in inventory
    }

    results = []

    for run in runs:

        path = paths[run["run_id"]] / "metadata.json"
        data = json.loads(path.read_text())

        config = data["configuration"]
        experiment = config["experiment"]
        traffic = config["traffic"]
        network = config["network"]
        monitoring = config["monitoring"]

        cameras, bitrate = map(int, run["profile"].split("x"))

        scenario = run["scenario"]

        checks = {
            "run_id": data["run_id"] == run["run_id"],
            "scenario": config["scenario"] == scenario,
            "repetition": int(data["repetition"])
                          == int(run["repetition"]),
            "cranes": experiment["cranes"] == int(run["cranes"]),
            "duration": experiment["duration_s"] == 60,
            "cameras": traffic["cameras_per_crane"] == cameras,
            "bitrate": traffic["camera_bitrate_mbps"] == bitrate,
            "command_size": traffic["command_size_bytes"] == 100,
            "command_interval": traffic["command_interval_ms"] == 10,
            "command_timeout": traffic["command_timeout_ms"] == 1000,
            "capacity": network["aggregate_capacity_mbps"] == 100,
            "pdu_mode": network["pdu_mode"] == (
                "shared" if scenario == "A" else "separate"
            ),
            "priority": network["urllc_priority"] == (scenario == "C"),
            "monitoring": monitoring["enabled"] is True,
            "capture_gtpu": monitoring["capture_gtpu"] is False
        }

        errors = [key for key, ok in checks.items() if not ok]

        results.append({
            "campaign": run["campaign"],
            "run_id": run["run_id"],
            "scenario": scenario,
            "repetition": run["repetition"],
            "cranes": experiment["cranes"],
            "duration_s": experiment["duration_s"],
            "cameras_per_crane": traffic["cameras_per_crane"],
            "camera_bitrate_mbps": traffic["camera_bitrate_mbps"],
            "command_size_bytes": traffic["command_size_bytes"],
            "command_interval_ms": traffic["command_interval_ms"],
            "command_timeout_ms": traffic["command_timeout_ms"],
            "capacity_ul_mbps": network["aggregate_capacity_mbps"],
            "pdu_mode": network["pdu_mode"],
            "urllc_priority": network["urllc_priority"],
            "status": "valid" if not errors else "review",
            "differences": ";".join(errors)
        })

    with (OUT / "parameters_audit.csv").open("w", newline="") as f:

        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)

    counts = Counter(r["status"] for r in results)

    print("=== AUDIT DES PARAMETRES EXPERIMENTAUX ===")
    print("Experiences uniques :", len(results))
    print("Configurations conformes :", counts["valid"])
    print("Configurations a examiner :", counts["review"])

    for row in results:
        if row["status"] == "review":
            print(row["run_id"], row["differences"])

    if counts["review"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
