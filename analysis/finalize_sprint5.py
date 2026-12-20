#!/usr/bin/env python3

import csv
import json
import shutil
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
PARTIAL = ROOT / "results/sprint5/partial"
OUT = ROOT / "results/sprint5/final"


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

    runs = read_csv(PARTIAL / "runs.csv")
    flows = read_csv(PARTIAL / "flows.csv")

    assert len(runs) == 63
    assert len(flows) == 594

    t2_runs = read_csv(
        PARTIAL / "sources/T2/runs_recalculated.csv"
    )

    t2_flows = read_csv(
        PARTIAL / "sources/T2/flows.csv"
    )

    assert len(t2_runs) == 27
    assert len(t2_flows) == 243

    for row in t2_runs + t2_flows:
        row["campaign"] = "T2"
        row["source_campaign"] = "T2"
        row["provenance"] = "T2"
        row["reused"] = False

    runs.extend(t2_runs)
    flows.extend(t2_flows)

    inventory = (
        read_csv(PARTIAL / "raw_audit.csv")
        + read_csv(PARTIAL / "raw_audit_t2.csv")
    )

    assert len(inventory) == 81
    assert all(
        r["status"] == "inventory_ok"
        for r in inventory
    )

    paths = {
        r["run_id"]: Path(r["raw_path"])
        for r in inventory
    }

    assert len(paths) == 81

    assert not read_csv(
        PARTIAL / "kpi_source_differences.csv"
    )

    assert not read_csv(
        PARTIAL / "t2_flow_source_audit.csv"
    )

    aggregation = read_csv(
        PARTIAL / "run_rtt_aggregation_audit.csv"
    )

    assert len(aggregation) == 90

    aggregation = {
        (r["campaign"], r["run_id"]): r
        for r in aggregation
    }

    t1_ids = {
        r["run_id"] for r in runs
        if r["campaign"] == "T1"
    }

    manifest = []
    unique_runs = []
    run_index = {}

    for run in runs:

        campaign = run["campaign"]
        run_id = run["run_id"]
        directory = paths[run_id]

        metadata = json.loads(
            (directory / "metadata.json").read_text()
        )

        assert metadata["status"] == "completed"

        config = metadata["configuration"]
        exp = config["experiment"]
        traffic = config["traffic"]
        network = config["network"]

        reused = campaign == "T3" and run_id in t1_ids

        source = "T1" if reused else campaign

        profile = (
            f"{traffic['cameras_per_crane']}x"
            f"{traffic['camera_bitrate_mbps']:g}"
        )

        assert config["scenario"] == run["scenario"]
        assert int(exp["cranes"]) == int(run["cranes"])
        assert int(metadata["repetition"]) == int(run["repetition"])

        assert float(network["aggregate_capacity_mbps"]) == float(
            run["capacity_ul_mbps"]
        )

        assert exp["duration_s"] == 60
        assert traffic["command_size_bytes"] == 100
        assert traffic["command_interval_ms"] == 10

        audit = aggregation[(campaign, run_id)]

        assert int(audit["received_commands"]) == int(
            run["urllc_received_commands"]
        )

        run.update({
            "source_campaign": source,
            "provenance": "T1_REUSED" if reused else campaign,
            "reused": reused,
            "profile": profile,
            "data_type": "real",
            "raw_path": str(directory),
            "rtt_aggregation": "pooled_received_echoes",
            "source_urllc_rtt_mean_ms": audit["original_rtt_mean_ms"],
            "source_urllc_rtt_p95_ms": audit["original_p95_ms"],
            "source_urllc_jitter_ms": audit["original_jitter_ms"]
        })

        key = (campaign, run_id)

        assert key not in run_index
        run_index[key] = run

        if not reused:
            unique_runs.append(run)

        manifest.append({
            "campaign": campaign,
            "source_campaign": source,
            "run_id": run_id,
            "scenario": run["scenario"],
            "cranes": exp["cranes"],
            "repetition": run["repetition"],
            "profile": profile,
            "duration_s": exp["duration_s"],
            "cameras_per_crane": traffic["cameras_per_crane"],
            "camera_bitrate_mbps": traffic["camera_bitrate_mbps"],
            "command_size_bytes": traffic["command_size_bytes"],
            "command_interval_ms": traffic["command_interval_ms"],
            "command_timeout_ms": traffic["command_timeout_ms"],
            "capacity_ul_mbps": network["aggregate_capacity_mbps"],
            "pdu_mode": network["pdu_mode"],
            "urllc_priority": network["urllc_priority"],
            "scope": "mandatory",
            "reused": reused,
            "data_type": "real",
            "status": "validated",
            "raw_audit_status": "inventory_ok",
            "raw_path": str(directory),
            "reuse_justification": (
                "Identical T1 profile; formal approval pending"
                if reused else ""
            )
        })

    unique_flows = []
    flow_keys = set()

    for flow in flows:

        key = (flow["campaign"], flow["run_id"])
        run = run_index[key]

        flow_key = (*key, flow["flow_id"])

        assert flow_key not in flow_keys
        flow_keys.add(flow_key)

        assert flow["data_type"] == "real"

        for field in (
            "profile", "source_campaign",
            "provenance", "reused", "raw_path"
        ):
            flow[field] = run[field]

        if not run["reused"]:
            unique_flows.append(flow)

    grouped = Counter(
        (f["campaign"], f["run_id"], f["service"])
        for f in flows
    )

    for row in manifest:

        key = (row["campaign"], row["run_id"])

        assert grouped[(*key, "video")] == (
            row["cranes"] * row["cameras_per_crane"]
        )

        assert grouped[(*key, "urllc")] == row["cranes"]

    assert Counter(r["campaign"] for r in runs) == {
        "T1": 36, "T2": 27, "T3": 27
    }

    assert len(runs) == 90
    assert len(unique_runs) == 81

    assert len(flows) == 837
    assert len(unique_flows) == 756

    assert Counter(f["service"] for f in flows) == {
        "video": 576,
        "urllc": 261
    }

    assert Counter(f["service"] for f in unique_flows) == {
        "video": 522,
        "urllc": 234
    }

    assert len({
        r["run_id"] for r in unique_runs
    }) == 81

    incidents = read_csv(PARTIAL / "incidents.csv")

    t2_incidents = [
        r for r in read_csv(
            PARTIAL / "sources/T2/attempts.csv"
        )
        if r["status"] != "valid"
    ]

    for row in t2_incidents:
        row["campaign"] = "T2"

    incidents.extend(t2_incidents)

    assert len(incidents) == 8

    OUT.mkdir(parents=True, exist_ok=True)

    write_csv(OUT / "manifest.csv", manifest)
    write_csv(OUT / "runs.csv", runs)
    write_csv(OUT / "flows.csv", flows)
    write_csv(OUT / "unique_runs.csv", unique_runs)
    write_csv(OUT / "unique_flows.csv", unique_flows)
    write_csv(OUT / "raw_audit.csv", inventory)
    write_csv(OUT / "incidents.csv", incidents)

    for name in (
        "excluded_runs.csv",
        "t2_kpi_differences.csv",
        "run_rtt_aggregation_audit.csv",
        "kpi_source_differences.csv",
        "t2_flow_source_audit.csv"
    ):
        shutil.copy2(PARTIAL / name, OUT / name)

    summary = {
        "status": "matrix_complete_reuse_approval_pending",
        "T1": 36,
        "T2": 27,
        "T3": 27,
        "target_matrix_entries": 90,
        "matrix_entries": len(runs),
        "unique_runs": len(unique_runs),
        "reused_runs": 9,
        "flow_entries": len(flows),
        "unique_flows": len(unique_flows),
        "video_flow_entries": 576,
        "urllc_flow_entries": 261,
        "raw_inventory_ok": len(inventory),
        "known_failed_attempts": len(incidents),
        "T3_extra_runs_excluded": 4,
        "T1_optional_8_cranes": 0,
        "synthetic_flows": 0,
        "T2_kpi_method_differences": 45,
        "T2_execution_git_version_missing": 27,
        "p95_method": "nearest_rank",
        "jitter_method": "population_standard_deviation",
        "rtt_run_aggregation": "pooled_received_echoes"
    }

    (OUT / "validation_summary.json").write_text(
        json.dumps(summary, indent=4) + "\n"
    )

    print("=== CONSOLIDATION FINALE SPRINT 5 ===")

    for key, value in summary.items():
        print(f"{key} : {value}")

    print("\nMATRICE : 90/90")
    print("DONNEES BRUTES : 81/81")
    print("CONSOLIDATION : OK")
    print("Dossier :", OUT)


if __name__ == "__main__":
    main()
