#!/usr/bin/env python3

import csv
import math
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/sprint5/partial"
SOURCES = OUT / "sources"

issues = []


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def issue(campaign, row, level, field, message):

    issues.append({
        "campaign": campaign,
        "run_id": row["run_id"],
        "flow_id": row.get("flow_id", ""),
        "level": level,
        "field": field,
        "message": message
    })


def number(campaign, row, field, maximum=None):

    try:
        value = float(row[field])

        if not math.isfinite(value) or value < 0:
            raise ValueError()

        if maximum is not None and value > maximum:
            raise ValueError()

        return value

    except (KeyError, ValueError, TypeError):

        issue(
            campaign, row, "error", field,
            "Valeur manquante ou invalide"
        )

        return None


def validate_commands(campaign, row, prefix=""):

    fields = [
        prefix + "sent_commands",
        prefix + "received_commands",
        prefix + "lost_commands"
    ]

    sent, received, lost = [
        number(campaign, row, field)
        for field in fields
    ]

    loss = number(
        campaign, row,
        prefix + "loss_percent", 100
    )

    if None not in (sent, received, lost, loss):

        if sent <= 0 or sent != received + lost:

            issue(
                campaign, row, "error", "commands",
                "Incoherence entre envois, receptions et pertes"
            )

        elif not math.isclose(
            loss, 100 * lost / sent,
            abs_tol=0.0001
        ):

            issue(
                campaign, row, "error", "loss_percent",
                "Taux de perte incorrect"
            )

        expected = (
            6000 * int(row["cranes"])
            if prefix else 6000
        )

        if abs(sent - expected) > expected * 0.01:

            issue(
                campaign, row, "warning", "generation",
                f"{sent}/{expected} commandes generees"
            )

    for field in ("rtt_mean_ms", "rtt_p95_ms", "jitter_ms"):
        number(campaign, row, prefix + field)


def audit_campaign(campaign):

    runs = read_csv(SOURCES / campaign / "runs.csv")
    flows = read_csv(SOURCES / campaign / "flows.csv")

    for run in runs:

        video = number(campaign, run, "video_total_mbps")
        cpu = number(campaign, run, "cpu_mean_percent", 100)

        number(campaign, run, "cpu_max_percent", 100)
        number(campaign, run, "cpu_saturation_percent", 100)
        number(campaign, run, "ram_mean_percent", 100)

        validate_commands(campaign, run, "urllc_")

        selected = [
            f for f in flows
            if f["run_id"] == run["run_id"]
        ]

        video_flows = [
            f for f in selected
            if f["service"] == "video"
        ]

        command_flows = [
            f for f in selected
            if f["service"] == "urllc"
        ]

        rates = [
            number(campaign, f, "throughput_mbps")
            for f in video_flows
        ]

        if video is not None and None not in rates:

            if not math.isclose(
                video, sum(rates), abs_tol=0.0001
            ):
                issue(
                    campaign, run, "error", "video_total_mbps",
                    "Somme des debits par flux incorrecte"
                )

        for key in (
            "sent_commands", "received_commands",
            "lost_commands"
        ):

            try:
                total = sum(int(f[key]) for f in command_flows)

                if total != int(run["urllc_" + key]):

                    issue(
                        campaign, run, "error", key,
                        "Total URLLC different des flux"
                    )

            except (ValueError, KeyError, TypeError):

                issue(
                    campaign, run, "error", key,
                    "Compteur URLLC invalide"
                )

        if cpu is not None and cpu >= 95:

            issue(
                campaign, run, "warning", "cpu_mean_percent",
                f"Saturation CPU : {cpu}%"
            )

    for flow in flows:

        if flow["data_type"] != "real":

            issue(
                campaign, flow, "error", "data_type",
                "Donnee non mesuree"
            )

        if flow["service"] == "video":

            number(campaign, flow, "throughput_mbps")
            number(campaign, flow, "loss_percent", 100)
            number(campaign, flow, "iperf_jitter_ms")

        elif flow["service"] == "urllc":

            validate_commands(campaign, flow)

    print(f"{campaign} : {len(runs)} essais, {len(flows)} flux")


def main():

    for campaign in ("T1", "T3"):
        audit_campaign(campaign)

    output = OUT / "kpi_audit.csv"

    with output.open("w", newline="") as f:

        writer = csv.DictWriter(f, fieldnames=[
            "campaign", "run_id", "flow_id",
            "level", "field", "message"
        ])

        writer.writeheader()
        writer.writerows(issues)

    counts = Counter(r["level"] for r in issues)

    print("\n=== AUDIT KPI ===")
    print("Erreurs :", counts["error"])
    print("Avertissements :", counts["warning"])

    for row in issues:

        if row["level"] == "error":
            print(row)

    print("Rapport :", output)

    if counts["error"]:
        print("KPI : VERIFICATION NECESSAIRE")
        raise SystemExit(1)

    print("KPI : CONTROLES DE COHERENCE OK")


if __name__ == "__main__":
    main()
