#!/usr/bin/env python3

import csv
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/sprint5/partial"

differences = []


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def read_json(path):
    return json.loads(path.read_text())


def compare(campaign, row, field, observed, tolerance=0.0001):

    expected = float(row[field])

    if not math.isclose(
        expected, observed,
        rel_tol=0, abs_tol=tolerance
    ):

        differences.append({
            "campaign": campaign,
            "run_id": row["run_id"],
            "flow_id": row.get("flow_id", ""),
            "field": field,
            "consolidated": expected,
            "raw": observed
        })


def verify_commands(campaign, flow, directory):

    path = directory / "raw" / f"{flow['flow_id']}.csv"

    rows = read_csv(path)

    sent = len(rows)
    lost = sum(int(r["perdu"]) for r in rows)
    received = sent - lost

    compare(campaign, flow, "sent_commands", sent, 0)
    compare(campaign, flow, "received_commands", received, 0)
    compare(campaign, flow, "lost_commands", lost, 0)
    compare(campaign, flow, "loss_percent", 100 * lost / sent)

    rtts = [
        (int(r["t_recu_ns"]) - int(r["t_envoi_ns"])) / 1e6
        for r in rows if r["perdu"] == "0"
    ]

    if rtts:

        compare(
            campaign, flow, "rtt_mean_ms",
            statistics.mean(rtts)
        )

        compare(
            campaign, flow, "jitter_ms",
            statistics.pstdev(rtts)
        )


def verify_video(campaign, flow, directory):

    name = flow["flow_id"]

    client = read_json(
        directory / "raw" / f"{name}.json"
    )

    receiver = read_json(
        directory / "raw" / f"{name}_receiver.json"
    )

    assert not client.get("error")
    assert not receiver.get("error")

    if campaign == "T3":

        summary = client["end"]["sum_received"]

    else:

        summary = receiver["end"].get("sum_received")

        if not summary:

            candidate = receiver["end"].get("sum", {})

            summary = (
                candidate if candidate.get("sender") is False
                else client["end"]["sum_received"]
            )

    compare(
        campaign, flow, "throughput_mbps",
        summary["bits_per_second"] / 1e6
    )

    if campaign == "T3":

        compare(
            campaign, flow, "sent_throughput_mbps",
            client["end"]["sum_sent"]["bits_per_second"] / 1e6
        )


def main():

    inventory = read_csv(OUT / "raw_audit.csv")

    assert len(inventory) == 54

    assert all(
        r["status"] == "inventory_ok" for r in inventory
    ), "Audit brut incomplet"

    paths = {
        row["run_id"]: Path(row["raw_path"])
        for row in inventory
    }

    total = 0

    for campaign in ("T1", "T3"):

        source = OUT / "sources" / campaign

        flows = read_csv(source / "flows.csv")
        runs = read_csv(source / "runs.csv")

        for flow in flows:

            directory = paths[flow["run_id"]]

            if flow["service"] == "urllc":
                verify_commands(campaign, flow, directory)

            elif flow["service"] == "video":
                verify_video(campaign, flow, directory)

            total += 1

        for run in runs:

            resources = read_json(
                paths[run["run_id"]]
                / "monitoring/resource_summary.json"
            )

            for field in (
                "cpu_mean_percent",
                "cpu_max_percent",
                "ram_mean_percent",
                "cpu_saturation_percent"
            ):
                compare(campaign, run, field, resources[field])

        print(campaign, ":", len(flows), "flux verifies")

    with (OUT / "kpi_source_differences.csv").open(
        "w", newline=""
    ) as f:

        writer = csv.DictWriter(f, fieldnames=[
            "campaign", "run_id", "flow_id",
            "field", "consolidated", "raw"
        ])

        writer.writeheader()
        writer.writerows(differences)

    print("\n=== VERIFICATION DES SOURCES KPI ===")
    print("Entrees de flux verifiees :", total)
    print("Differences :", len(differences))

    for row in differences[:20]:
        print(row)

    if differences:
        print("VERIFICATION COMPLEMENTAIRE NECESSAIRE")
        raise SystemExit(1)

    print("KPI CONTROLES : CONFORMES AUX SOURCES")


if __name__ == "__main__":
    main()
