#!/usr/bin/env python3

import csv
import json
import argparse
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "results/sprint5/partial"
SOURCES = OUTPUT / "sources"


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def validate_matrix(rows, expected, keys):

    actual = {
        tuple(str(r[k]) for k in keys)
        for r in rows
    }

    assert len(rows) == len(expected)
    assert actual == expected
    assert len({r["run_id"] for r in rows}) == len(rows)


def validate_flows(runs, flows, campaign):

    assert all(
        f["data_type"] == "real"
        for f in flows
    )

    assert {f["run_id"] for f in flows} == {
        r["run_id"] for r in runs
    }

    for run in runs:

        selected = [
            f for f in flows
            if f["run_id"] == run["run_id"]
        ]

        cranes = int(run["cranes"])

        cameras = (
            2 if campaign == "T1"
            else int(run["cameras_per_crane"])
        )

        counts = Counter(
            f["service"] for f in selected
        )

        assert counts["video"] == cranes * cameras
        assert counts["urllc"] == cranes

        assert len({
            f["flow_id"] for f in selected
        }) == len(selected)

        assert all(
            float(f["capacity_ul_mbps"])
            == float(run["capacity_ul_mbps"])
            for f in selected
        )


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--partial", action="store_true")
    args = parser.parse_args()

    if not args.partial:
        parser.error("T2 non integree : utiliser --partial")

    t1 = read_csv(SOURCES / "T1/runs.csv")
    t3 = read_csv(SOURCES / "T3/runs.csv")

    f1 = read_csv(SOURCES / "T1/flows.csv")
    f3 = read_csv(SOURCES / "T3/flows.csv")

    extra = read_csv(
        SOURCES / "T3/extra_runs_flows.csv"
    )

    expected_t1 = {
        (s, str(n), str(r))
        for s in "ABC"
        for n in (1, 2, 3, 5)
        for r in (1, 2, 3)
    }

    expected_t3 = {
        (p, s, str(r))
        for p in ("2x5", "4x5", "2x10")
        for s in "ABC"
        for r in (1, 2, 3)
    }

    validate_matrix(
        t1, expected_t1,
        ("scenario", "cranes", "repetition")
    )

    validate_matrix(
        t3, expected_t3,
        ("profile", "scenario", "repetition")
    )

    validate_flows(t1, f1, "T1")
    validate_flows(t3, f3, "T3")

    assert len(f1) == len(f3) == 297

    assert all(
        float(r["capacity_ul_mbps"]) == 100
        for r in t1 + t3
    )

    assert all(int(r["cranes"]) == 3 for r in t3)

    reused = {
        r["run_id"] for r in t3
        if r["source_campaign"] == "T1_REUSED"
    }

    reference = {
        r["run_id"] for r in t1
        if int(r["cranes"]) == 3
    }

    assert reused == reference
    assert len(reused) == 9

    ids1 = {r["run_id"] for r in t1}
    ids3 = {r["run_id"] for r in t3}

    assert ids1 & ids3 == reused

    extra_ids = {r["run_id"] for r in extra}

    assert len(extra_ids) == 4
    assert not extra_ids & (ids1 | ids3)

    manifest = []

    for campaign, runs in (("T1", t1), ("T3", t3)):

        for r in runs:

            if campaign == "T1":
                source = "T1"
                profile = "2x5"
                raw_path = f"results/raw/T1/{r['run_id']}"
            else:
                source = r["source_campaign"]
                profile = r["profile"]
                raw_path = r["run_path"]

            manifest.append({
                "campaign": campaign,
                "source_campaign": source,
                "run_id": r["run_id"],
                "scenario": r["scenario"],
                "cranes": r["cranes"],
                "repetition": r["repetition"],
                "profile": profile,
                "capacity_ul_mbps": r["capacity_ul_mbps"],
                "raw_path": raw_path,
                "matrix_status": "validated",
                "raw_audit_status": "pending",
                "reused": source == "T1_REUSED"
            })

    with (OUTPUT / "manifest.csv").open(
        "w", newline=""
    ) as f:

        writer = csv.DictWriter(
            f, fieldnames=list(manifest[0])
        )

        writer.writeheader()
        writer.writerows(manifest)

    summary = {
        "status": "partial",
        "target_matrix_entries": 90,
        "T1": len(t1),
        "T2": "pending",
        "T3": len(t3),
        "matrix_entries": len(manifest),
        "unique_runs": len(ids1 | ids3),
        "reused_T1_in_T3": len(reused),
        "extra_T3_runs_excluded": len(extra_ids),
        "flow_entries": len(f1 + f3),
        "synthetic_flows": 0,
        "raw_audit_status": "pending"
    }

    (OUTPUT / "validation_summary.json").write_text(
        json.dumps(summary, indent=4) + "\n"
    )

    print("=== VALIDATION PARTIELLE SPRINT 5 ===")

    for key, value in summary.items():
        print(f"{key} : {value}")

    print("T1/T3 : MATRICES CONFORMES")
    print("T2 ET AUDIT BRUT : EN ATTENTE")


if __name__ == "__main__":
    main()
