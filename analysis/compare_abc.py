#!/usr/bin/env python3

import argparse
import csv
import json
import math
from pathlib import Path

from parse_iperf import parse_iperf
from parse_cmd import calculate_kpis


def read_json(path):
    return json.loads(path.read_text())


def video_kpis(run, camera):

    receiver = run / "raw" / f"crane1_camera{camera}_receiver.json"
    data = read_json(receiver)
    source = receiver

    if not data["end"].get("sum_received"):

        summary = data["end"].get("sum", {})

        if summary.get("sender") is False:
            data["end"]["sum_received"] = summary
        else:
            source = run / "raw" / f"crane1_camera{camera}.json"
            data = read_json(source)

    test = data["start"]["test_start"]

    if test.get("reverse") or test.get("bidir"):
        raise ValueError("Flux video non UL")

    result = parse_iperf(data)

    result["source_file"] = str(source.relative_to(run))

    return result


def command_kpis(run):

    path = run / "raw/crane1_urllc.csv"

    with path.open() as f:
        rows = list(csv.DictReader(f))

    if len(rows) != 6000:
        raise ValueError("Nombre de commandes incorrect")

    rtts = []
    lost = 0

    for seq, row in enumerate(rows):

        if int(row["seq"]) != seq:
            raise ValueError("Sequence incorrecte")

        if row["perdu"] == "1":

            if row["rtt_ms"] or row["t_recu_ns"]:
                raise ValueError("Champs de perte incoherents")

            lost += 1

        elif row["perdu"] == "0":

            send = int(row["t_envoi_ns"])
            recv = int(row["t_recu_ns"])

            rtt = (recv - send) / 1_000_000

            if rtt < 0 or not math.isclose(
                rtt,
                float(row["rtt_ms"]),
                abs_tol=0.001,
                rel_tol=0
            ):
                raise ValueError("RTT incoherent")

            rtts.append(rtt)

        else:
            raise ValueError("Valeur de perte invalide")

    result = calculate_kpis(rtts, len(rows), lost)

    result["source_file"] = str(path.relative_to(run))

    return result


def write_csv(path, rows):

    fields = list(dict.fromkeys(
        key for row in rows for key in row
    ))

    with path.open("w", newline="", encoding="utf-8") as f:

        writer = csv.DictWriter(f, fieldnames=fields)

        writer.writeheader()
        writer.writerows(rows)


def main():

    parser = argparse.ArgumentParser()

    for scenario in ("a", "b", "c"):
        parser.add_argument(f"--run-{scenario}", type=Path, required=True)

    parser.add_argument("--output-dir", type=Path, required=True)

    args = parser.parse_args()

    flows = []
    matrix = []

    for scenario in ("A", "B", "C"):

        run = getattr(args, f"run_{scenario.lower()}")

        metadata = read_json(run / "metadata.json")

        if metadata["status"] != "completed":
            raise ValueError(f"Run {scenario} non valide")

        if metadata["scenario"] != scenario:
            raise ValueError("Scenario incorrect")

        config = metadata["configuration"]

        common = {
            "scenario": scenario,
            "run_id": metadata["run_id"],
            "data_type": "real_pilot"
        }

        video1 = video_kpis(run, 1)
        video2 = video_kpis(run, 2)
        cmd = command_kpis(run)

        flows.append({
            **common,
            "flow_id": "crane1_camera1",
            **video1
        })

        flows.append({
            **common,
            "flow_id": "crane1_camera2",
            **video2
        })

        flows.append({
            **common,
            "flow_id": "crane1_urllc",
            "direction": "DL_UL",
            **cmd
        })

        monitor = read_json(
            run / "monitoring/resource_summary.json"
        )

        matrix.append({
            **common,
            "pdu_mode": config["network"]["pdu_mode"],
            "urllc_priority": config["network"]["urllc_priority"],
            "capacity_ul_mbps": config["network"]["aggregate_capacity_mbps"],
            "video1_mbps": video1["throughput_mbps"],
            "video2_mbps": video2["throughput_mbps"],
            "video_total_mbps": round(
                video1["throughput_mbps"] +
                video2["throughput_mbps"], 6
            ),
            "video1_loss_percent": video1["loss_percent"],
            "video2_loss_percent": video2["loss_percent"],
            "video1_jitter_ms": video1["iperf_jitter_ms"],
            "video2_jitter_ms": video2["iperf_jitter_ms"],
            "commands_sent": cmd["sent_commands"],
            "commands_received": cmd["received_commands"],
            "commands_lost": cmd["lost_commands"],
            "commands_loss_percent": cmd["loss_percent"],
            "rtt_mean_ms": cmd["rtt_mean_ms"],
            "rtt_p95_ms": cmd["rtt_p95_ms"],
            "rtt_jitter_ms": cmd["jitter_ms"],
            "cpu_mean_percent": monitor["cpu_mean_percent"],
            "cpu_max_percent": monitor["cpu_max_percent"],
            "ram_mean_percent": monitor["ram_mean_percent"],
            "vcpu": metadata["versions"]["vcpu"]["stdout"].strip()
        })

        print(f"\n=== SCENARIO {scenario} ===")
        print("Debit video total :", matrix[-1]["video_total_mbps"])
        print("RTT moyen :", cmd["rtt_mean_ms"], "ms")
        print("RTT p95 :", cmd["rtt_p95_ms"], "ms")
        print("Gigue RTT :", cmd["jitter_ms"], "ms")
        print("Perte commandes :", cmd["loss_percent"], "%")

    args.output_dir.mkdir(parents=True, exist_ok=True)

    write_csv(args.output_dir / "pilot_flows.csv", flows)
    write_csv(args.output_dir / "pilot_matrix.csv", matrix)

    print("\nCSV GENERES :", args.output_dir)


if __name__ == "__main__":
    main()
