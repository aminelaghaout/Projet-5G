#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import Counter

from audit_sprint5_raw import audit

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/sprint5/partial"
SOURCE = OUT / "sources/T2"

RAW = Path.home() / "workspaces/m4-urllc/results/raw/T2"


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


def key(row):
    return (
        int(row["capacity_ul_mbps"]),
        row["scenario"],
        int(row["repetition"])
    )


def main():

    runs = read_csv(SOURCE / "runs.csv")
    planned = read_csv(SOURCE / "manifest.csv")
    journal = read_csv(SOURCE / "tc_journal.csv")

    expected = {
        (cap, s, r)
        for cap in (25, 50, 100)
        for s in "ABC"
        for r in (1, 2, 3)
    }

    assert len(runs) == len(planned) == len(journal) == 27
    assert {key(r) for r in runs} == expected
    assert {key(r) for r in planned} == expected

    ids = {r["run_id"] for r in runs}

    assert len(ids) == 27

    existing = read_csv(OUT / "unique_runs.csv")

    assert not ids.intersection(
        r["run_id"] for r in existing
    )

    state = json.loads(
        (RAW / "t2_campaign_state.json").read_text()
    )

    attempts = state["attempts"]

    valid = [
        a for a in attempts
        if a["status"] == "valid"
    ]

    assert len(valid) == 27
    assert {a["run_id"] for a in valid} == ids

    directories = {
        p.parent.name
        for p in RAW.glob("*/metadata.json")
    }

    assert directories == ids

    tc = {r["run_id"]: r for r in journal}

    assert set(tc) == ids

    manifest = []
    audits = []
    parameters = []
    version_warnings = []

    for r in runs:

        run_id = r["run_id"]
        cap, scenario, repetition = key(r)

        assert int(r["cranes"]) == 3
        assert int(r["cameras_per_crane"]) == 2
        assert int(r["camera_bitrate_mbps"]) == 5
        assert float(r["video_target_mbps"]) == 30

        directory = RAW / run_id

        data = json.loads(
            (directory / "metadata.json").read_text()
        )

        config = data["configuration"]
        exp = config["experiment"]
        traffic = config["traffic"]
        network = config["network"]
        monitoring = config["monitoring"]

        assert data["run_id"] == run_id
        assert data["status"] == "completed"
        assert data["scenario"] == scenario
        assert int(data["repetition"]) == repetition
        assert config["scenario"] == scenario

        assert exp["cranes"] == 3
        assert exp["duration_s"] == 60
        assert traffic["cameras_per_crane"] == 2
        assert traffic["camera_bitrate_mbps"] == 5
        assert traffic["command_size_bytes"] == 100
        assert traffic["command_interval_ms"] == 10
        assert traffic["command_timeout_ms"] == 1000

        assert network["aggregate_capacity_mbps"] == cap
        assert network["pdu_mode"] == (
            "shared" if scenario == "A" else "separate"
        )
        assert network["urllc_priority"] == (scenario == "C")

        assert monitoring["enabled"]
        assert not monitoring["capture_gtpu"]

        assert key(tc[run_id]) == key(r)
        assert tc[run_id]["interface"] == "vh2"
        assert tc[run_id]["tc_mode"] == (
            "prio" if scenario == "C" else "baseline"
        )

        if data["versions"]["git_commit"]["exit_code"] != 0:
            version_warnings.append({
                "run_id": run_id,
                "warning": "Commit Git execution non disponible"
            })

        row = {
            "campaign": "T2",
            "source_campaign": "T2",
            "run_id": run_id,
            "scenario": scenario,
            "cranes": 3,
            "repetition": repetition,
            "profile": "2x5",
            "capacity_ul_mbps": cap,
            "raw_path": r["run_path"],
            "matrix_status": "validated",
            "raw_audit_status": "pending",
            "reused": False
        }

        result = audit(row)

        audits.append(result)

        row["raw_audit_status"] = result["status"]
        manifest.append(row)

        parameters.append({
            "run_id": run_id,
            "scenario": scenario,
            "repetition": repetition,
            "cranes": 3,
            "duration_s": 60,
            "cameras_per_crane": 2,
            "camera_bitrate_mbps": 5,
            "capacity_ul_mbps": cap,
            "pdu_mode": network["pdu_mode"],
            "urllc_priority": network["urllc_priority"],
            "status": "valid"
        })

    write_csv(OUT / "manifest_t2.csv", manifest)
    write_csv(OUT / "raw_audit_t2.csv", audits)
    write_csv(OUT / "parameters_audit_t2.csv", parameters)
    write_csv(SOURCE / "attempts.csv", attempts)

    counts = Counter(r["status"] for r in audits)

    print("=== VALIDATION T2 ===")
    print("Matrice :", len(runs), "/ 27")
    print("Tentatives :", dict(Counter(
        a["status"] for a in attempts
    )))
    print("Audit brut :", dict(counts))
    print("Parametres conformes :", len(parameters))
    print("Versions Git manquantes :", len(version_warnings))

    for a in attempts:
        if a["status"] != "valid":
            print("INCIDENT :", a)

    for r in audits:
        if r["status"] != "inventory_ok":
            print("ANOMALIE :", r)

    (OUT / "t2_version_warnings.json").write_text(
        json.dumps(version_warnings, indent=4) + "\n"
    )

    assert counts["inventory_ok"] == 27

    print("T2 : MATRICE ET INVENTAIRE CONFORMES")


if __name__ == "__main__":
    main()
