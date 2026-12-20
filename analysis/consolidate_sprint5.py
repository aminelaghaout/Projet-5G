#!/usr/bin/env python3

import csv
import json
import argparse
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/sprint5/partial"


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):

    fields = list(dict.fromkeys(
        key for row in rows for key in row
    ))

    with path.open("w", newline="") as f:

        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--partial", action="store_true")
    args = parser.parse_args()

    if not args.partial:
        parser.error("T2 en attente : utiliser --partial")

    inventory = read_csv(OUT / "raw_audit.csv")

    assert len(inventory) == 54

    assert all(
        r["status"] == "inventory_ok"
        for r in inventory
    )

    audit = read_csv(OUT / "kpi_audit.csv")

    assert not any(r["level"] == "error" for r in audit)

    source_audit = read_csv(
        OUT / "kpi_source_differences.csv"
    )

    assert not source_audit, "Differences KPI a examiner"

    p95 = read_csv(OUT / "p95_audit.csv")

    assert len(p95) == 180

    assert all(
        "nearest_rank" in r["matching_methods"]
        for r in p95
    )

    manifest = read_csv(OUT / "manifest.csv")

    mapping = {
        (r["campaign"], r["run_id"]): r
        for r in manifest
    }

    inventory_ids = {
        r["run_id"]: r for r in inventory
    }

    runs = []
    flows = []

    for campaign in ("T1", "T3"):

        source = OUT / "sources" / campaign

        for filename, destination in (
            ("runs.csv", runs),
            ("flows.csv", flows)
        ):

            for row in read_csv(source / filename):

                reference = mapping[
                    campaign, row["run_id"]
                ]

                provenance = reference["source_campaign"]

                destination.append({
                    **row,
                    "campaign": campaign,
                    "source_campaign": (
                        "T1" if provenance == "T1_REUSED"
                        else provenance
                    ),
                    "provenance": provenance,
                    "reused": (
                        provenance == "T1_REUSED"
                    ),
                    "profile": reference["profile"],
                    "raw_path": reference["raw_path"],
                    "data_type": "real",
                    "raw_audit_status": inventory_ids[
                        row["run_id"]
                    ]["status"]
                })

    assert len(runs) == 63
    assert len(flows) == 594

    unique_runs = {
        r["run_id"]: r
        for r in runs if not r["reused"]
    }

    unique_flows = {
        (r["run_id"], r["flow_id"]): r
        for r in flows if not r["reused"]
    }

    assert len(unique_runs) == 54
    assert len(unique_flows) == 513

    write_csv(OUT / "runs.csv", runs)
    write_csv(OUT / "flows.csv", flows)

    write_csv(
        OUT / "unique_runs.csv",
        list(unique_runs.values())
    )

    write_csv(
        OUT / "unique_flows.csv",
        list(unique_flows.values())
    )

    incidents = []

    attempts = read_csv(
        OUT / "sources/T1/attempts.csv"
    )

    for row in attempts:
        if row["status"] != "valid":
            incidents.append({
                "campaign": "T1",
                **row
            })

    write_csv(OUT / "incidents.csv", incidents)

    extra = read_csv(
        OUT / "sources/T3/extra_runs_flows.csv"
    )

    excluded = {}

    for row in extra:

        excluded[row["run_id"]] = {
            "campaign": "T3",
            "run_id": row["run_id"],
            "profile": row["profile"],
            "scenario": row["scenario"],
            "repetition": row["repetition"],
            "reason": "Repetition supplementaire hors matrice principale"
        }

    write_csv(
        OUT / "excluded_runs.csv",
        list(excluded.values())
    )

    for row in manifest:

        row["raw_audit_status"] = inventory_ids[
            row["run_id"]
        ]["status"]

    write_csv(OUT / "manifest.csv", manifest)

    summary = {
        "status": "partial",
        "target_matrix_entries": 90,
        "T1": 36,
        "T2": "pending",
        "T3": 27,
        "matrix_entries": len(runs),
        "unique_runs": len(unique_runs),
        "reused_runs": 9,
        "flow_entries": len(flows),
        "unique_flows": len(unique_flows),
        "T1_incidents": len(incidents),
        "T3_extra_runs_excluded": len(excluded),
        "kpi_errors": 0,
        "p95_method": "nearest_rank",
        "synthetic_flows": 0,
        "raw_inventory_ok": len(inventory)
    }

    (OUT / "validation_summary.json").write_text(
        json.dumps(summary, indent=4) + "\n"
    )

    print("=== CONSOLIDATION PARTIELLE SPRINT 5 ===")

    for key, value in summary.items():
        print(f"{key} : {value}")

    print(
        "Flux uniques par service :",
        dict(Counter(
            r["service"] for r in unique_flows.values()
        ))
    )

    print("T2 : EN ATTENTE")


if __name__ == "__main__":
    main()
